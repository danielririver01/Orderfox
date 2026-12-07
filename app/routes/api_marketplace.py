"""API v1 del marketplace para el cliente móvil y la operación comercial."""
from flask import Blueprint, jsonify, request

from app.routes.api_marketplace_checkout import (
    CHECKOUT_PATHS,
    CHECKOUT_SCHEMAS,
    checkout_bp,
)
from app.routes.api_marketplace_mp import MP_PATHS, mp_connect_bp
from app.routes.api_marketplace_orders import ORDER_PATHS, ORDER_SCHEMAS, orders_bp
from app.routes.api_marketplace_support import (
    SUPPORT_PATHS,
    SUPPORT_SCHEMAS,
    support_bp,
)
from app.routes.api_merchant_dossiers import DOSSIER_PATHS, dossiers_bp
from app.routes.marketplace_control import control_bp
from app.services.marketplace_delivery_context import (
    DeliveryContextError,
    parse_coordinates,
    resolve_delivery_quote,
    resolve_store,
)
from app.services.marketplace_discovery_service import (
    featured_products,
    get_store_detail,
    list_categories,
    list_stores,
    search,
)
from app.utils.auth import require_auth
from app.utils.jwt_auth import get_current_user_jwt

api_marketplace_bp = Blueprint('api_marketplace', __name__, url_prefix='/api/v1/marketplace')
api_marketplace_bp.register_blueprint(dossiers_bp)
api_marketplace_bp.register_blueprint(orders_bp)
api_marketplace_bp.register_blueprint(support_bp)
api_marketplace_bp.register_blueprint(checkout_bp)
api_marketplace_bp.register_blueprint(control_bp)
api_marketplace_bp.register_blueprint(mp_connect_bp)

OPENAPI = {
    'openapi': '3.0.3',
    'info': {'title': 'VELZIA Marketplace API v1', 'version': '1.0.0'},
    'servers': [{'url': '/api/v1/marketplace'}],
    'paths': {
        **DOSSIER_PATHS,
        **MP_PATHS,
        **ORDER_PATHS,
        **SUPPORT_PATHS,
        **CHECKOUT_PATHS,
        '/orders': {**ORDER_PATHS['/orders'], **CHECKOUT_PATHS['/orders']},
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
        '/products/featured': {'get': {
            'operationId': 'listFeaturedProducts', 'summary': 'Productos destacados de tiendas publicadas',
            'parameters': [{'name': 'limit', 'in': 'query', 'required': False,
                            'schema': {'type': 'integer', 'minimum': 1, 'maximum': 50, 'default': 12}}],
            'responses': {'200': {'description': 'Productos marcados como destacados',
                'content': {'application/json': {'schema': {'$ref': '#/components/schemas/FeaturedProductList'}}}}},
        }},
        '/app-version': {'get': {
            'operationId': 'getMarketplaceAppVersion',
            'summary': 'Versión mínima soportada por app móvil',
            'description': 'Pública (se consulta antes del login). Una app por debajo de '
                           'min_version muestra la pantalla «actualiza para seguir».',
            'parameters': [
                {'name': 'app', 'in': 'query', 'required': True,
                 'schema': {'type': 'string', 'enum': ['clientes', 'comercios', 'repartidores']}},
                {'name': 'version', 'in': 'query', 'required': True,
                 'schema': {'type': 'string', 'example': '1.0.0'}},
            ],
            'responses': {
                '200': {'description': 'Estado de actualización',
                        'content': {'application/json': {'schema': {'$ref': '#/components/schemas/AppVersionResponse'}}}},
                '400': {'description': 'App desconocida o versión inválida'},
            },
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
        **CHECKOUT_SCHEMAS,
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
                'cover_image': {'type': 'string', 'nullable': True},
                'category_ids': {'type': 'array', 'items': {'type': 'integer'}},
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
                'category_id': {'type': 'integer'}, 'is_available': {'type': 'boolean'},
                'image_url': {'type': 'string', 'nullable': True},
                'modifiers': {'type': 'array', 'items': {'type': 'object', 'properties': {
                    'id': {'type': 'integer'}, 'name': {'type': 'string'}, 'price': {'type': 'integer'},
                }}}}},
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
        'FeaturedProduct': {'type': 'object',
            'required': ['id', 'name', 'price', 'restaurant_id', 'restaurant_name'],
            'properties': {
                'id': {'type': 'integer'}, 'name': {'type': 'string'}, 'price': {'type': 'integer'},
                'image_url': {'type': 'string', 'nullable': True},
                'restaurant_id': {'type': 'integer'}, 'restaurant_name': {'type': 'string'}}},
        'FeaturedProductList': {'type': 'object', 'properties': {'success': {'type': 'boolean'},
            'data': {'type': 'array', 'items': {'$ref': '#/components/schemas/FeaturedProduct'}}}},
        'AppVersionResponse': {'type': 'object', 'properties': {'success': {'type': 'boolean'},
            'data': {'type': 'object',
                'required': ['app', 'installed_version', 'min_version', 'latest_version',
                             'update_required', 'update_available'],
                'properties': {
                    'app': {'type': 'string', 'enum': ['clientes', 'comercios', 'repartidores']},
                    'installed_version': {'type': 'string'},
                    'min_version': {'type': 'string'},
                    'latest_version': {'type': 'string'},
                    'update_required': {'type': 'boolean',
                        'description': 'Bloquea el arranque: la app está por debajo de la mínima soportada'},
                    'update_available': {'type': 'boolean',
                        'description': 'Solo avisa: hay una versión más nueva publicada'},
                    'store_url': {'type': 'string', 'nullable': True,
                        'description': 'Destino de «Actualizar ahora»; null si aún no hay tienda'}}}}},
        'DeliveryQuoteRequest': {'type': 'object', 'required': ['store_id', 'lat', 'lng'],
            'properties': {'store_id': {'type': 'integer'}, 'lat': {'type': 'number', 'minimum': -90, 'maximum': 90},
                'lng': {'type': 'number', 'minimum': -180, 'maximum': 180}}},
        'DeliveryQuoteResponse': {'type': 'object', 'properties': {'success': {'type': 'boolean'},
            'data': {'type': 'object', 'properties': {'zone': {'type': 'string', 'enum': ['promise', 'extended']},
                'distance_km': {'type': 'number'}, 'delivery_fee': {'type': 'integer'},
                'eta_min': {'type': 'integer'}, 'currency': {'type': 'string', 'enum': ['COP']},
                'pricing_version': {'$ref': '#/components/schemas/MarketplacePricingVersion'}}}}},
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


@api_marketplace_bp.route('/products/featured')
def featured_products_endpoint():
    limit = request.args.get('limit', default=12, type=int) or 12
    limit = max(1, min(limit, 50))
    return jsonify({'success': True, 'data': featured_products(limit=limit)})


@api_marketplace_bp.route('/app-version')
def app_version():
    """VLZ-53 [1.6]: versión mínima soportada por app (decisión M6).

    Consulta **pública** — la app la hace al arrancar, antes de tener sesión.
    Solo orquesta: la política de versiones vive en
    `marketplace_app_version_service`.
    """
    from app.services import marketplace_app_version_service as app_versions

    try:
        status = app_versions.app_version_status(
            request.args.get('app', '').strip(),
            request.args.get('version', '').strip(),
        )
    except app_versions.AppVersionError as exc:
        return jsonify({'success': False, 'error': str(exc), 'error_code': exc.code}), 400
    return jsonify({'success': True, 'data': status})





@api_marketplace_bp.route('/delivery/quote', methods=['POST'])
def delivery_quote():
    """VLZ-55: cotización de entrega. NO crea pedido.

    La resolución de tienda, geometría, zona y proveedor vive en
    `marketplace_delivery_context` (compartida con el carrito).
    """
    body = request.get_json(silent=True) or {}
    store_id = body.get('store_id')
    if not store_id or body.get('lat') is None or body.get('lng') is None:
        return jsonify({'success': False, 'error': 'store_id, lat y lng son requeridos'}), 400
    try:
        # Las coordenadas se validan antes de buscar la tienda: mismo contrato
        # de errores que antes de extraer el contexto.
        lat, lng = parse_coordinates(body.get('lat'), body.get('lng'))
    except DeliveryContextError as exc:
        return jsonify({'success': False, 'error': exc.message}), exc.status
    store = resolve_store(store_id)
    if store is None:
        return jsonify({'success': False, 'error': 'Tienda no encontrada'}), 404
    try:
        quote = resolve_delivery_quote(store, lat, lng)
    except DeliveryContextError as exc:
        return jsonify({'success': False, 'error': exc.message}), exc.status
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
