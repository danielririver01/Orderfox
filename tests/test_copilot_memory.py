"""
Tests de la memoria persistente del Copilot (Fase M1).

Cubre: detección del comando «Recuerda que…» (y sus falsos amigos),
CRUD del servicio con alcance por usuario, topes, el bloque que viaja
en el contexto del análisis, el flujo completo del comando en
handle_post_message (gratis, sin LLM, incluso sin datos) y que la
migración cuelgue de la única cabeza de Alembic.
"""

from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

from app.models import User
from app.services.insights import conversation_service as cs
from app.services.insights import memory_service, prompt_builder
from app.services.insights.memory_service import (
    MAX_ACTIVE_MEMORIES,
    MAX_CONTENT_CHARS,
    detect_kind,
    detect_memory_command,
)
from app.services.insights.message_handler import handle_post_message


def _other_user(db, sample_restaurant):
    u = User(
        restaurant_id=sample_restaurant.id,
        username='otro',
        email='otro@test.com',
        password=generate_password_hash('TestPass123'),
        clerk_id='clerk_otro_456',
    )
    db.session.add(u)
    db.session.commit()
    return u


class TestDetectMemoryCommand:
    @pytest.mark.parametrize('text,expected', [
        ('Recuerda que cerramos los lunes', 'Cerramos los lunes'),
        ('recuerda que el proveedor de carne es Don José',
         'El proveedor de carne es Don José'),
        ('Por favor recuerda que no vendemos alcohol',
         'No vendemos alcohol'),
        ('Recuerda: el horario de cocina es hasta las 10',
         'El horario de cocina es hasta las 10'),
        ('Ten en cuenta que abrimos a las 9 am', 'Abrimos a las 9 am'),
        ('No olvides que el arriendo sube en enero',
         'El arriendo sube en enero'),
        ('No te olvides de pagar la nómina el 30',
         'Pagar la nómina el 30'),
        ('Guarda en tu memoria que el margen objetivo es 30%',
         'El margen objetivo es 30%'),
        ('Quiero que recuerdes que prefiero resúmenes cortos',
         'Prefiero resúmenes cortos'),
        ('Anota que los martes no abrimos', 'Los martes no abrimos'),
    ])
    def test_commands_detected(self, text, expected):
        assert detect_memory_command(text) == expected

    @pytest.mark.parametrize('text', [
        '¿Recuerdas cuánto vendí ayer?',
        'Recuerdas cuánto vendí ayer?',
        'Recuerda que vendí ayer?',
        '¿Cuánto vendí hoy?',
        'Quiero ver las ventas de ayer',
        # «Ten en cuenta X» sin «que» es una instrucción para ESTE
        # análisis, no un hecho permanente: no debe secuestrar el turno.
        'Ten en cuenta las ventas del fin de semana para el análisis',
        'Recuerda',
        '',
        None,
    ])
    def test_non_commands_ignored(self, text):
        assert detect_memory_command(text) is None


class TestDetectKind:
    def test_preference(self):
        assert detect_kind(
            'Prefiero comparaciones contra el mes pasado') == 'preference'
        assert detect_kind('Me gusta que respondas con tablas') == 'preference'

    def test_fact(self):
        assert detect_kind('Cerramos los lunes') == 'fact'
        assert detect_kind('El proveedor de queso es La Vaquita') == 'fact'


class TestMemoryService:
    def test_create_and_list(self, db, sample_user, sample_restaurant):
        mem, created = memory_service.create_memory(
            sample_user.id, sample_restaurant.id, 'Cerramos los lunes')
        assert created is True
        assert mem.status == 'active'
        listed = memory_service.list_memories(sample_user.id)
        assert [m.content for m in listed] == ['Cerramos los lunes']

    def test_duplicate_not_created(self, db, sample_user, sample_restaurant):
        memory_service.create_memory(
            sample_user.id, sample_restaurant.id, 'Cerramos los lunes')
        _mem, created = memory_service.create_memory(
            sample_user.id, sample_restaurant.id, 'cerramos los lunes.')
        assert created is False
        assert memory_service.count_active(sample_user.id) == 1

    def test_scoped_by_user(self, db, sample_user, sample_restaurant):
        other = _other_user(db, sample_restaurant)
        mem, _ = memory_service.create_memory(
            sample_user.id, sample_restaurant.id, 'Cerramos los lunes')
        # Otro usuario: ni ve, ni edita, ni borra la memoria ajena.
        assert memory_service.list_memories(other.id) == []
        assert memory_service.get_memory(mem.id, other.id) is None
        assert memory_service.update_memory(
            mem.id, other.id, content='Hackeado') is None
        assert memory_service.delete_memory(mem.id, other.id) is False
        # El dueño sí puede todo.
        updated = memory_service.update_memory(
            mem.id, sample_user.id, content='Cerramos lunes y martes')
        assert updated.content == 'Cerramos lunes y martes'
        assert memory_service.delete_memory(mem.id, sample_user.id) is True
        assert memory_service.list_memories(sample_user.id) == []

    def test_content_validation(self, db, sample_user, sample_restaurant):
        with pytest.raises(ValueError):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id, 'ok')
        with pytest.raises(ValueError):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id,
                'x' * (MAX_CONTENT_CHARS + 1))

    def test_active_cap(self, db, sample_user, sample_restaurant):
        for i in range(MAX_ACTIVE_MEMORIES):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id,
                f'Hecho número {i} del negocio')
        with pytest.raises(ValueError):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id, 'Un hecho de más')

    def test_context_block_caps(self, db, sample_user, sample_restaurant):
        for i in range(25):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id, f'Hecho {i} importante')
        block = memory_service.memory_context_block(sample_user.id)
        assert len(block) == 20  # BLOCK_MAX_ITEMS
        assert block[0] == 'Hecho 0 importante'


class TestMemoryInjection:
    def test_memory_reaches_prompt(self, db, sample_user, sample_restaurant):
        memory_service.create_memory(
            sample_user.id, sample_restaurant.id, 'Cerramos los lunes')
        block = memory_service.memory_context_block(sample_user.id)
        messages = prompt_builder.build_analysis_messages(
            user_message='¿cómo van las ventas?',
            context={'user_memory': block},
            history=[],
            restaurant_name=sample_restaurant.name,
        )
        joined = '\n'.join(m.get('content', '') for m in messages)
        assert 'Cerramos los lunes' in joined
        assert 'user_memory' in joined


class TestMemoryCommandEndToEnd:
    def test_command_saves_memory_and_is_free(
            self, db, sample_user, sample_restaurant):
        # Restaurante sin datos (etapa 0): el comando funciona igual,
        # porque vive antes de las guardas de madurez.
        conv = cs.create_conversation(sample_user.id, sample_restaurant.id)
        resp = handle_post_message(
            conv.id, sample_user, conv,
            {'content': 'Recuerda que cerramos los lunes'})
        data = resp.get_json()
        assert data['success'] is True
        assert data['type'] == 'quick'
        assert data['metadata']['type'] == 'memory'
        assert data['metadata']['credits_used'] == 0
        assert 'Cerramos los lunes' in data['content']
        mems = memory_service.list_memories(sample_user.id)
        assert [m.content for m in mems] == ['Cerramos los lunes']

    def test_command_twice_reports_duplicate(
            self, db, sample_user, sample_restaurant):
        conv = cs.create_conversation(sample_user.id, sample_restaurant.id)
        handle_post_message(
            conv.id, sample_user, conv,
            {'content': 'Recuerda que cerramos los lunes'})
        resp = handle_post_message(
            conv.id, sample_user, conv,
            {'content': 'Recuerda que cerramos los lunes'})
        data = resp.get_json()
        assert 'Ya lo tenía' in data['content']
        assert memory_service.count_active(sample_user.id) == 1

    def test_normal_question_not_hijacked(
            self, db, sample_user, sample_restaurant):
        conv = cs.create_conversation(sample_user.id, sample_restaurant.id)
        resp = handle_post_message(
            conv.id, sample_user, conv,
            {'content': 'Recuerdas cuánto vendí ayer?'})
        data = resp.get_json()
        meta = data.get('metadata') or {}
        assert meta.get('type') != 'memory'
        assert memory_service.list_memories(sample_user.id) == []


class TestMemoryRoutesRegistered:
    def test_memory_routes_exist(self, app):
        rules = {str(r) for r in app.url_map.iter_rules()}
        assert '/insights/api/memory' in rules
        assert '/insights/api/memory/<int:mid>' in rules


class TestMigrationChain:
    def test_memory_migration_hangs_from_single_head(self):
        text = Path(
            'migrations/versions/b8c9d0e1f2a3_add_copilot_memories.py'
        ).read_text()
        assert "revision = 'b8c9d0e1f2a3'" in text
        assert "down_revision = 'f6a7b8c9d0e1'" in text
        assert 'copilot_memories' in text


class TestPlanLimits:
    """La memoria respira según el plan (tabla aprobada por producto)."""

    def _set_plan(self, db, restaurant, plan_type, days=30):
        from datetime import datetime, timedelta, timezone
        restaurant.plan_type = plan_type
        restaurant.is_active = True
        restaurant.subscription_expires_at = (
            datetime.now(timezone.utc) + timedelta(days=days))
        db.session.commit()

    def test_no_subscription_uses_trial_rules(
            self, db, sample_user, sample_restaurant):
        # Sin suscripción activa (expires_at None) → Prueba Premium:
        # en Orderfox no hay plan «Free».
        sample_restaurant.subscription_expires_at = None
        db.session.commit()
        limits = memory_service.limits_for(sample_user)
        assert limits['tier'] == 'trial'
        assert limits['max_memories'] == 5
        assert limits['context_items'] == 5
        assert limits['auto_suggest'] is False
        assert limits['plan_name'] == 'Prueba Premium'

    def test_elite_tier(self, db, sample_user, sample_restaurant):
        self._set_plan(db, sample_restaurant, 'elite')
        limits = memory_service.limits_for(sample_user)
        assert limits['tier'] == 'elite'
        assert limits['max_memories'] == 100
        assert limits['context_items'] == 25
        assert limits['plan_name'] == 'Élite'
        assert limits['auto_suggest'] is True

    def test_trial_is_a_taste_not_the_ceiling(
            self, db, sample_user, sample_restaurant):
        # Como los tokens (prueba 50): ni ilimitado ni poco. La
        # entrada de la escalera (5) y jamás el techo de Élite.
        self._set_plan(db, sample_restaurant, 'trial')
        limits = memory_service.limits_for(sample_user)
        assert limits['tier'] == 'trial'
        assert limits['max_memories'] == 5
        assert limits['context_items'] == 5
        assert limits['plan_name'] == 'Prueba Premium'
        assert limits['auto_suggest'] is False
        for i in range(5):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id,
                f'Hecho {i} del negocio', limits=limits)
        with pytest.raises(ValueError, match='Prueba Premium'):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id,
                'Un hecho de más', limits=limits)

    def test_expired_plan_falls_back_to_trial(
            self, db, sample_user, sample_restaurant):
        self._set_plan(db, sample_restaurant, 'elite', days=-30)
        limits = memory_service.limits_for(sample_user)
        assert limits['tier'] == 'trial'
        assert limits['max_memories'] == 5

    def test_create_respects_tier_cap(
            self, db, sample_user, sample_restaurant):
        self._set_plan(db, sample_restaurant, 'emprendedor')
        limits = memory_service.limits_for(sample_user)
        for i in range(20):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id,
                f'Hecho {i} del negocio', limits=limits)
        with pytest.raises(ValueError, match='Emprendedor'):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id,
                'Un hecho de más', limits=limits)

    def test_block_respects_tier_items(
            self, db, sample_user, sample_restaurant):
        self._set_plan(db, sample_restaurant, 'crecimiento')
        limits = memory_service.limits_for(sample_user)
        for i in range(20):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id,
                f'Hecho {i} del negocio')
        block = memory_service.memory_context_block(
            sample_user.id, limits=limits)
        assert len(block) == 15

    def test_downgrade_never_deletes(
            self, db, sample_user, sample_restaurant):
        # Con Élite guarda 8; al vencer el plan (reglas de prueba)
        # conserva los 8: solo no puede crear más y el bloque se
        # recorta a 5.
        self._set_plan(db, sample_restaurant, 'elite')
        for i in range(8):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id,
                f'Hecho {i} del negocio',
                limits=memory_service.limits_for(sample_user))
        self._set_plan(db, sample_restaurant, 'elite', days=-30)
        trial_limits = memory_service.limits_for(sample_user)
        assert memory_service.count_active(sample_user.id) == 8
        assert len(memory_service.memory_context_block(
            sample_user.id, limits=trial_limits)) == 5
        with pytest.raises(ValueError):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id,
                'Otro hecho', limits=trial_limits)

    def test_handler_enforces_trial_cap_on_expired_plan(
            self, db, sample_user, sample_restaurant):
        # Plan vencido → reglas de prueba (tope 5) vía handler.
        self._set_plan(db, sample_restaurant, 'emprendedor', days=-30)
        conv = cs.create_conversation(sample_user.id, sample_restaurant.id)
        for i in range(5):
            resp = handle_post_message(
                conv.id, sample_user, conv,
                {'content': f'Recuerda que hecho {i} del negocio'})
            assert 'lo recordaré' in resp.get_json()['content']
        resp = handle_post_message(
            conv.id, sample_user, conv,
            {'content': 'Recuerda que un hecho extra del negocio'})
        content = resp.get_json()['content']
        assert 'límite' in content and 'Prueba Premium' in content
        assert memory_service.count_active(sample_user.id) == 5


class TestMemoryToggle:
    """Interruptor general de la memoria (Ajustes del Copilot, M2)."""

    def test_enabled_by_default(self, db, sample_user):
        assert memory_service.memory_enabled(sample_user) is True

    def test_block_empty_when_disabled(
            self, db, sample_user, sample_restaurant):
        memory_service.create_memory(
            sample_user.id, sample_restaurant.id, 'Cerramos los lunes')
        assert memory_service.memory_context_block(
            sample_user.id, enabled=False) == []
        assert memory_service.memory_context_block(sample_user.id) == [
            'Cerramos los lunes']

    def test_create_blocked_when_disabled(
            self, db, sample_user, sample_restaurant):
        with pytest.raises(ValueError, match='desactivada'):
            memory_service.create_memory(
                sample_user.id, sample_restaurant.id,
                'Cerramos los lunes', enabled=False)
        assert memory_service.count_active(sample_user.id) == 0

    def test_command_reports_disabled_and_saves_nothing(
            self, db, sample_user, sample_restaurant):
        sample_user.copilot_memory_enabled = False
        db.session.commit()
        conv = cs.create_conversation(sample_user.id, sample_restaurant.id)
        resp = handle_post_message(
            conv.id, sample_user, conv,
            {'content': 'Recuerda que cerramos los lunes'})
        data = resp.get_json()
        assert data['metadata']['type'] == 'memory'
        assert 'desactivada' in data['content']
        assert memory_service.count_active(sample_user.id) == 0

    def test_pending_creation_not_blocked_by_toggle(
            self, db, sample_user, sample_restaurant):
        # El interruptor frena guardados activos; una propuesta pending
        # (M3) puede nacer igual: el usuario decide al confirmarla.
        memory, created = memory_service.create_memory(
            sample_user.id, sample_restaurant.id, 'Sugerencia futura',
            source='auto', status='pending', enabled=False)
        assert created and memory.status == 'pending'

    def test_settings_route_registered(self, app):
        rules = {str(r) for r in app.url_map.iter_rules()}
        assert '/insights/api/memory/settings' in rules


class TestMemoryToggleMigration:
    def test_toggle_migration_chains_from_memory_migration(self):
        text = Path(
            'migrations/versions/'
            'e1f2a3b4c5d6_user_copilot_memory_enabled.py').read_text()
        assert "revision = 'e1f2a3b4c5d6'" in text
        assert "down_revision = 'b8c9d0e1f2a3'" in text
        assert 'copilot_memory_enabled' in text
