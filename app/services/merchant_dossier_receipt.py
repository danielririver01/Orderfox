"""Constancia PDF del texto aceptado y su evidencia, sin descargar documentos privados."""
import io
import json
import textwrap

from PIL import Image, ImageDraw, ImageFont

from app.services.merchant_dossier_service import verify


def render_receipt(row):
    verify(row)
    snapshot = json.loads(row.snapshot)
    lines = [
        'VELZIA - Constancia de aceptación digital',
        f'Expediente: {row.id} / Comercio: {row.restaurant_id}',
        f'Cuenta: {row.owner_id} / Correo: {snapshot["email"]}',
        f'Nombre declarado: {snapshot["legal_name"]}',
        f'Documento declarado: {snapshot["document_id"]}',
        f'Aceptación UTC: {row.accepted_at.isoformat()}',
        f'Versión: {snapshot["contract"]["version"]}',
        f'Hash del contrato: {snapshot["contract"]["sha256"]}',
        f'Sello de evidencia: {row.seal}',
        f'Estado: {row.status}',
        f'Revisor: {row.reviewed_by or "Pendiente"}',
        f'Motivo: {row.reason or "Pendiente de revisión manual"}',
        '', 'Texto aceptado', '', snapshot['contract']['text'],
    ]
    wrapped = []
    for line in '\n'.join(lines).splitlines():
        wrapped.extend(textwrap.wrap(line, width=88) or [''])
    font = ImageFont.load_default(size=18)
    pages = []
    for offset in range(0, len(wrapped), 60):
        page = Image.new('RGB', (1240, 1754), 'white')
        draw = ImageDraw.Draw(page)
        for index, line in enumerate(wrapped[offset:offset + 60]):
            draw.text((72, 72 + index * 26), line, fill='black', font=font)
        pages.append(page)
    output = io.BytesIO()
    pages[0].save(output, format='PDF', save_all=True, append_images=pages[1:], resolution=150)
    return output.getvalue()
