"""VLZ-51 [1.4]: API v1 pública de descubrimiento del marketplace.

Contrato para el api-client móvil. Endpoints de solo lectura; sin auth de
cliente todavía (el JWT llega con [1.3]).
"""
from flask import Blueprint, jsonify, request

from app.services.marketplace_discovery_service import (
    get_store_detail, list_categories, list_stores, search,
)

api_marketplace_bp = Blueprint('api_marketplace', __name__, url_prefix='/api/v1/marketplace')

OPENAPI = {
    'openapi': '3.0.3',
    'info': {'title': 'VELZIA Marketplace API v1 — Descubrimiento', 'version': '1.0.0'},
    'paths': {
        '/api/v1/marketplace/categories': {'get': {'summary': 'Categorías marketplace'}},
        '/api/v1/marketplace/stores': {'get': {'summary': 'Listado de tiendas aprobadas',
                                              'parameters': ['category_id', 'q', 'zone_id']}},
        '/api/v1/marketplace/stores/{id}': {'get': {'summary': 'Detalle de tienda + productos'}},
        '/api/v1/marketplace/search': {'get': {'summary': 'Búsqueda de tiendas y productos',
                                              'parameters': ['q']}},
        '/api/v1/marketplace/openapi.json': {'get': {'summary': 'Este contrato'}},
    },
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
    from app.models import Restaurant
    from app.services.delivery_quote_service import quote_delivery

    body = request.get_json(silent=True) or {}
    store_id = body.get('store_id')
    lat = body.get('lat')
    lng = body.get('lng')
    if not store_id or lat is None or lng is None:
        return jsonify({'success': False, 'error': 'store_id, lat y lng son requeridos'}), 400
    store = Restaurant.query.filter(
        Restaurant.id == store_id,
        Restaurant.marketplace_enabled.is_(True),
        Restaurant.marketplace_status == 'approved',
    ).first()
    if store is None:
        return jsonify({'success': False, 'error': 'Tienda no encontrada'}), 404
    # Coordenadas del comercio: en producción vienen de store.location (PostGIS);
    # también se aceptan explícitas en el body (tests/edge cases).
    origin = body.get('store_lat'), body.get('store_lng')
    if origin[0] is None or origin[1] is None:
        return jsonify({'success': False, 'error': 'Ubicación de la tienda no disponible'}), 422
    quote = quote_delivery((float(origin[0]), float(origin[1])), (float(lat), float(lng)))
    return jsonify({'success': True, 'data': quote})
