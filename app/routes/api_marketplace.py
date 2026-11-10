"""API v1 del marketplace para el cliente móvil y la operación comercial."""
import math

from flask import Blueprint, current_app, jsonify, request
from app.routes.api_marketplace_orders import ORDER_PATHS, ORDER_SCHEMAS, orders_bp
from app.routes.api_marketplace_support import SUPPORT_PATHS, SUPPORT_SCHEMAS, support_bp
from app.utils.auth import require_auth
from app.utils.jwt_auth import get_current_user_jwt

from app.services.marketplace_discovery_service import (
    get_store_detail, list_categories, list_stores, search,
)

api_marketplace_bp = Blueprint('api_marketplace', __name__, url_prefix='/api/v1/marketplace')
api_marketplace_bp.register_blueprint(orders_bp)
api_marketplace_bp.register_blueprint(support_bp)

OPENAPI = {
    'openapi': '3.0.3',
    'info': {'title': 'VELZIA Marketplace API v1', 'version': '1.0.0'},
    'servers': [{'url': '/api/v1/marketplace'}],
    'paths': {
        **ORDER_PATHS,
        **SUPPORT_PATHS,
        '/categories': {'get': {
            'operationId': 'listMarketplaceCategories', 'summary': 'Listar categorías',
            'responses': {'200': {'description': 'Categorías disponibles',
                'content': {'application/json': {'schema': {'$ref': '#/components/schemas/CategoryList'}}}}},
        }},
        '/stores': {'get': {
            'operationId': 'listMarketplaceStores', 'summary': 'Listar tiendas aprobadas',
            'parameters': [
                {'name': 'category_id', 'in': 'query', 'schema': {'type': 'integer'}},
                {'name': 'zone_id', 'in': 'query', 'schema': {'type': 'integer'}},
                {'name': 'q', 'in': 'query', 'schema': {'type': 'string'}},
            ],
            'responses': {'200': {'description': 'Tiendas; incluye is_open_now',
                'content': {'application/json': {'schema': {'$ref': '#/components/schemas/StoreList'}}}}},
        }},
        '/stores/{store_id}': {'get': {
            'operationId': 'getMarketplaceStore', 'summary': 'Detalle y menú de tienda',
            'parameters': [{'name': 'store_id', 'in': 'path', 'required': True,
                            'schema': {'type': 'integer'}}],
            'responses': {
                '200': {'description': 'Tienda, categorías y productos',
                        'content': {'application/json': {'schema': {'$ref': '#/components/schemas/StoreDetailResponse'}}}},
                '404': {'description': 'Tienda no encontrada'},
            },
        }},
        '/search': {'get': {
            'operationId': 'searchMarketplace', 'summary': 'Buscar tiendas y productos',
            'parameters': [{'name': 'q', 'in': 'query', 'required': True,
                            'schema': {'type': 'string', 'minLength': 1}}],
            'responses': {'200': {'description': 'Resultados de búsqueda',
                'content': {'application/json': {'schema': {'$ref': '#/components/schemas/SearchResponse'}}}}},
        }},
        '/operator/pending': {'get': {
            'operationId': 'listPendingMerchantStores', 'summary': 'Listar solicitudes pendientes',
            'security': [{'BearerAuth': []}],
            'responses': {'200': {'description': 'Solicitudes que esperan revisión'}},
        }},
        '/operator/stores/{store_id}/review': {'post': {
            'operationId': 'reviewMerchantStore', 'summary': 'Aprobar o rechazar una solicitud',
            'security': [{'BearerAuth': []}],
            'parameters': [{'name': 'store_id', 'in': 'path', 'required': True, 'schema': {'type': 'integer'}}],
            'requestBody': {'required': True, 'content': {'application/json': {
                'schema': {'type': 'object', 'required': ['decision', 'reason'], 'properties': {
                    'decision': {'type': 'string', 'enum': ['approved', 'rejected']},
                    'reason': {'type': 'string', 'minLength': 1}}}}}},
            'responses': {'200': {'description': 'Decisión guardada y auditada'},
                '403': {'description': 'Se requiere rol operator'}, '404': {'description': 'Solicitud pendiente no encontrada'}},
        }},
        '/merchant/onboarding': {'put': {
            'operationId': 'submitMerchantStore', 'summary': 'Enviar alta para revisión del equipo',
            'security': [{'BearerAuth': []}],
            'requestBody': {'required': True, 'content': {'application/json': {
                'schema': {'$ref': '#/components/schemas/MerchantOnboardingRequest'}}}},
            'responses': {'202': {'description': 'Solicitud recibida y pendiente de revisión',
                'content': {'application/json': {'schema': {'$ref': '#/components/schemas/StoreOnboardingResponse'}}}},
                '400': {'description': 'Datos incompletos o inválidos'},
                '401': {'description': 'No autenticado'},
                '403': {'description': 'Se requiere cuenta propietaria de comercio'}},
        }},
        '/delivery/quote': {'post': {
            'operationId': 'quoteDelivery', 'summary': 'Cotizar entrega sin crear pedido',
            'requestBody': {'required': True, 'content': {'application/json': {
                'schema': {'$ref': '#/components/schemas/DeliveryQuoteRequest'}}}},
            'responses': {
                '200': {'description': 'Cotización', 'content': {'application/json': {
                    'schema': {'$ref': '#/components/schemas/DeliveryQuoteResponse'}}}},
                '400': {'description': 'Solicitud o coordenadas inválidas'},
                '404': {'description': 'Tienda no encontrada'},
                '422': {'description': 'Tienda sin ubicación registrada'},
                '503': {'description': 'Proveedor de rutas no configurado o no disponible'},
            },
        }},
    },
    'components': {
      'securitySchemes': {'BearerAuth': {'type': 'http', 'scheme': 'bearer', 'bearerFormat': 'JWT'}},
      'schemas': {
        **ORDER_SCHEMAS,
        **SUPPORT_SCHEMAS,
        'MerchantOnboardingRequest': {'type': 'object', 'required': ['address', 'lat', 'lng', 'category_ids', 'business_hours'],
            'properties': {'address': {'type': 'string', 'minLength': 1}, 'lat': {'type': 'number', 'minimum': -90, 'maximum': 90},
                'lng': {'type': 'number', 'minimum': -180, 'maximum': 180},
                'category_ids': {'type': 'array', 'minItems': 1, 'items': {'type': 'integer'}},
                'business_hours': {'type': 'array', 'minItems': 1, 'items': {'type': 'object', 'required': ['weekday', 'opens_at', 'closes_at'],
                    'properties': {'weekday': {'type': 'integer', 'minimum': 0, 'maximum': 6},
                        'opens_at': {'type': 'string', 'pattern': '^([01]\\d|2[0-3]):[0-5]\\d$'},
                        'closes_at': {'type': 'string', 'pattern': '^([01]\\d|2[0-3]):[0-5]\\d$'}}}}}},
        'StoreOnboardingResponse': {'type': 'object', 'properties': {'success': {'type': 'boolean'},
            'data': {'type': 'object', 'properties': {'store_id': {'type': 'integer'},
                'marketplace_status': {'type': 'string', 'enum': ['pending']}, 'published': {'type': 'boolean', 'enum': [False]}}}}},
        'Category': {'type': 'object', 'required': ['id', 'name', 'slug'], 'properties': {
            'id': {'type': 'integer'}, 'name': {'type': 'string'}, 'slug': {'type': 'string'}}},
        'Store': {'type': 'object', 'required': ['id', 'name', 'is_open_now', 'is_new', 'rating'],
            'properties': {
                'id': {'type': 'integer'}, 'name': {'type': 'string'},
                'slug': {'type': 'string', 'nullable': True},
                'address': {'type': 'string', 'nullable': True},
                'zone_id': {'type': 'integer', 'nullable': True},
                'marketplace_status': {'type': 'string'},
                'is_open_now': {'type': 'boolean', 'description': 'Tienda cerrada se marca, nunca se oculta'},
                'rating': {'type': 'number', 'nullable': True, 'minimum': 1, 'maximum': 5,
                           'description': 'Nota verificada de la tienda; null si no alcanza la muestra mínima'},
                'review_count': {'type': 'integer', 'description': 'Reseñas verificadas de pedidos entregados'},
                'is_new': {'type': 'boolean', 'description': 'True cuando no hay muestra suficiente de reseñas'},
                'badge': {'type': 'string', 'nullable': True, 'enum': ['Nuevo', None],
                          'description': 'Etiqueta «Nuevo» para tiendas sin reseñas suficientes'}}},
        'Product': {'type': 'object', 'required': ['id', 'name', 'price', 'category_id', 'is_available'],
            'properties': {'id': {'type': 'integer'}, 'name': {'type': 'string'},
                'description': {'type': 'string', 'nullable': True}, 'price': {'type': 'integer'},
                'category_id': {'type': 'integer'}, 'is_available': {'type': 'boolean'}}},
        'CategoryList': {'type': 'object', 'properties': {'success': {'type': 'boolean'},
            'data': {'type': 'array', 'items': {'$ref': '#/components/schemas/Category'}}}},
        'StoreList': {'type': 'object', 'properties': {'success': {'type': 'boolean'},
            'data': {'type': 'array', 'items': {'$ref': '#/components/schemas/Store'}}}},
        'StoreDetailResponse': {'type': 'object', 'properties': {'success': {'type': 'boolean'},
            'data': {'type': 'object', 'properties': {
                'store': {'$ref': '#/components/schemas/Store'},
                'categories': {'type': 'array', 'items': {'type': 'object'}},
                'products': {'type': 'array', 'items': {'$ref': '#/components/schemas/Product'}}}}}},
        'SearchResponse': {'type': 'object', 'properties': {'success': {'type': 'boolean'},
            'data': {'type': 'object', 'properties': {'stores': {'type': 'array', 'items': {'$ref': '#/components/schemas/Store'}},
                'products': {'type': 'array', 'items': {'type': 'object'}}}}}},
        'DeliveryQuoteRequest': {'type': 'object', 'required': ['store_id', 'lat', 'lng'],
            'properties': {'store_id': {'type': 'integer'}, 'lat': {'type': 'number', 'minimum': -90, 'maximum': 90},
                'lng': {'type': 'number', 'minimum': -180, 'maximum': 180}}},
        'DeliveryQuoteResponse': {'type': 'object', 'properties': {'success': {'type': 'boolean'},
            'data': {'type': 'object', 'properties': {'zone': {'type': 'string', 'enum': ['promise', 'extended']},
                'distance_km': {'type': 'number'}, 'delivery_fee': {'type': 'integer'},
                'eta_min': {'type': 'integer'}, 'currency': {'type': 'string', 'enum': ['COP']}}}}},
    }},
}


@api_marketplace_bp.route('/openapi.json')
def openapi():
    return jsonify(OPENAPI)


@api_marketplace_bp.route('/categories')
def categories():
    return jsonify({'success': True, 'data': [
        {'id': c.id, 'name': c.name, 'slug': c.slug} for c in list_categories()]})


@api_marketplace_bp.route('/stores')
def stores():
    category_id = request.args.get('category_id', type=int)
    zone_id = request.args.get('zone_id', type=int)
    q = request.args.get('q') or None
    return jsonify({'success': True, 'data': list_stores(category_id=category_id, q=q, zone_id=zone_id)})


@api_marketplace_bp.route('/stores/<int:store_id>')
def store_detail(store_id):
    detail = get_store_detail(store_id)
    if detail is None:
        return jsonify({'success': False, 'error': 'Tienda no encontrada'}), 404
    return jsonify({'success': True, 'data': detail})


@api_marketplace_bp.route('/search')
def search_endpoint():
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify({'success': False, 'error': 'q es requerido'}), 400
    return jsonify({'success': True, 'data': search(q)})


@api_marketplace_bp.route('/delivery/quote', methods=['POST'])
def delivery_quote():
    """VLZ-55: cotización de entrega. NO crea pedido."""
    import re

    from sqlalchemy import func
    from app import db
    from app.models import DeliveryZone, Restaurant
    from app.services.delivery_quote_service import (
        GoogleRoutesProvider, HaversineRouteProvider, RouteProviderError, quote_delivery,
    )

    body = request.get_json(silent=True) or {}
    store_id = body.get('store_id')
    lat = body.get('lat')
    lng = body.get('lng')
    if not store_id or lat is None or lng is None:
        return jsonify({'success': False, 'error': 'store_id, lat y lng son requeridos'}), 400
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        return jsonify({'success': False, 'error': 'Coordenadas inválidas'}), 400
    if not math.isfinite(lat) or not math.isfinite(lng):
        return jsonify({'success': False, 'error': 'Coordenadas inválidas'}), 400
    store = Restaurant.query.filter(
        Restaurant.id == store_id,
        Restaurant.marketplace_enabled.is_(True),
        Restaurant.marketplace_status == 'approved',
    ).first()
    if store is None:
        return jsonify({'success': False, 'error': 'Tienda no encontrada'}), 404
    if not (-90 <= float(lat) <= 90 and -180 <= float(lng) <= 180):
        return jsonify({'success': False, 'error': 'Coordenadas inválidas'}), 400
    # Nunca confiar en store_lat/store_lng enviados por el cliente: producirían
    # tarifas manipulables. PostGIS extrae coordenadas de la geometría persistida.
    location = store.location
    origin = None
    promise_zone = None
    if location:
        if db.engine.dialect.name == 'postgresql':
            y, x = db.session.query(
                func.ST_Y(Restaurant.location), func.ST_X(Restaurant.location)
            ).filter(Restaurant.id == store.id).one()
            if x is not None and y is not None:
                origin = (float(y), float(x))
        else:
            # SQLite de tests almacena el POINT como WKT, no simula PostGIS.
            match = re.fullmatch(r'\s*POINT\s*\(\s*(-?[0-9.]+)\s+(-?[0-9.]+)\s*\)\s*', str(location), re.I)
            if match:
                origin = (float(match.group(2)), float(match.group(1)))
    if origin is None:
        return jsonify({'success': False, 'error': 'Ubicación de la tienda no disponible'}), 422
    if db.engine.dialect.name == 'postgresql':
        promise_zone = False
        if store.zone_id is not None:
            promise_zone = bool(db.session.query(func.ST_Covers(
                DeliveryZone.polygon,
                func.ST_SetSRID(func.ST_MakePoint(float(lng), float(lat)), 4326),
            )).filter(
                DeliveryZone.id == store.zone_id,
                DeliveryZone.is_active.is_(True),
            ).scalar())
    api_key = current_app.config.get('GOOGLE_ROUTES_API_KEY')
    if api_key:
        route_provider = GoogleRoutesProvider(api_key)
    elif current_app.testing:
        # Fallback geométrico únicamente para tests automatizados.
        route_provider = HaversineRouteProvider()
    else:
        current_app.logger.error('GOOGLE_ROUTES_API_KEY falta; no se cotiza con distancia aproximada')
        return jsonify({'success': False, 'error': 'Cotización de rutas no disponible'}), 503
    try:
        quote = quote_delivery(origin, (lat, lng), route_provider=route_provider,
                              in_promise_zone=promise_zone)
    except RouteProviderError:
        current_app.logger.warning('Google Routes no disponible al cotizar store_id=%s', store.id)
        return jsonify({'success': False, 'error': 'No se pudo calcular la ruta; intenta de nuevo'}), 503
    return jsonify({'success': True, 'data': quote})


@api_marketplace_bp.route('/merchant/onboarding', methods=['PUT'])
@require_auth
def merchant_onboarding():
    """Alta inicial: datos válidos -> solicitud pendiente de revisión humana."""
    from app.services.marketplace_onboarding_service import submit_store

    user = get_current_user_jwt()
    if user is None or user.role != 'owner' or user.restaurant is None:
        return jsonify({'success': False, 'error': 'Se requiere una cuenta propietaria de comercio'}), 403
    try:
        store = submit_store(user, request.get_json(silent=True))
    except ValueError as exc:
        return jsonify({'success': False, 'error': str(exc)}), 400
    return jsonify({'success': True, 'data': {
        'store_id': store.id,
        'marketplace_status': store.marketplace_status,
        'published': bool(store.marketplace_enabled),
    }}), 202


@api_marketplace_bp.route('/operator/pending', methods=['GET'])
@require_auth
def operator_pending():
    from sqlalchemy import func
    from app import db
    from app.models import BusinessHour, Restaurant, RestaurantMarketplaceCategory
    from app.services.marketplace_onboarding_service import pending_review_queue

    operator = get_current_user_jwt()
    if operator is None or operator.role != 'operator':
        return jsonify({'success': False, 'error': 'Se requiere rol operador'}), 403
    data = []
    for store in pending_review_queue():
        location_wkt = str(store.location) if store.location is not None else None
        if location_wkt and db.engine.dialect.name == 'postgresql':
            location_wkt = db.session.query(func.ST_AsText(Restaurant.location)).filter(
                Restaurant.id == store.id).scalar()
        data.append({
            'id': store.id, 'name': store.name, 'address': store.address,
            'status': store.marketplace_status, 'location_wkt': location_wkt,
            'category_ids': [row.category_id for row in RestaurantMarketplaceCategory.query.filter_by(
                restaurant_id=store.id).all()],
            'business_hours': [{
                'weekday': h.weekday, 'opens_at': h.opens_at.strftime('%H:%M'),
                'closes_at': h.closes_at.strftime('%H:%M'),
            } for h in BusinessHour.query.filter_by(restaurant_id=store.id).order_by(
                BusinessHour.weekday).all()],
        })
    return jsonify({'success': True, 'data': data})


@api_marketplace_bp.route('/operator/stores/<int:store_id>/review', methods=['POST'])
@require_auth
def operator_review(store_id):
    from app.services.marketplace_onboarding_service import review_store

    operator = get_current_user_jwt()
    if operator is None or operator.role != 'operator':
        return jsonify({'success': False, 'error': 'Se requiere rol operador'}), 403
    body = request.get_json(silent=True) or {}
    try:
        store = review_store(operator, store_id, body.get('decision'), body.get('reason'))
    except ValueError as exc:
        return jsonify({'success': False, 'error': str(exc)}), 400
    if store is None:
        return jsonify({'success': False, 'error': 'Solicitud pendiente no encontrada'}), 404
    return jsonify({'success': True, 'data': {
        'store_id': store.id, 'marketplace_status': store.marketplace_status,
        'published': bool(store.marketplace_enabled),
    }})
