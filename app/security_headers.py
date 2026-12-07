"""Cabeceras comunes, con política estricta de privacidad para OAuth Connect."""
from flask import current_app, request


def apply_security_headers(response):
    """
    Inyectar cabeceras para prevenir que el navegador cachee páginas protegidas.
    Esto evita que el botón 'Atrás' funcione después del logout.
    No aplicar a archivos estáticos (CSS, JS, imágenes).
    """
    if not request.path.startswith('/static'):
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, post-check=0, pre-check=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '-1'

    # Security headers
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-XSS-Protection'] = '0'
    connect = request.blueprint == 'api_marketplace.marketplace_mp_connect'
    response.headers['Referrer-Policy'] = 'no-referrer' if connect else 'strict-origin-when-cross-origin'
    if connect:
        response.headers['Cache-Control'] = 'no-store'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' 'unsafe-eval' "
        "cdn.jsdelivr.net cdn.tailwindcss.com "
        "oriented-tortoise-50.clerk.accounts.dev clerk.velzia.shop "
        "challenges.cloudflare.com *.protect.clerk.com; "
        "style-src 'self' 'unsafe-inline' "
        "fonts.googleapis.com cdn.jsdelivr.net; "
        "font-src 'self' fonts.gstatic.com data:; "
        "img-src 'self' data: blob: res.cloudinary.com img.clerk.com images.unsplash.com; "
        "connect-src 'self' cdn.jsdelivr.net oriented-tortoise-50.clerk.accounts.dev clerk.velzia.shop "
        "challenges.cloudflare.com *.protect.clerk.com; "
        "frame-src 'self' oriented-tortoise-50.clerk.accounts.dev clerk.velzia.shop "
        "challenges.cloudflare.com *.protect.clerk.com; "
        "worker-src 'self' blob:"
    )

    # HSTS solo si no está en debug
    if not current_app.debug:
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'

    # No leak server version
    response.headers.pop('Server', None)

    return response
