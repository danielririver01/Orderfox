"""QA explícita: Expo sintético abierto en emulador, API aislada en 5100."""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SERIAL = os.environ.get('HUB_QA_ANDROID_SERIAL', 'emulator-5554')
OUTPUT = Path('.pytest_cache/hub-onboarding')


def adb(*args):
    return subprocess.run(['adb', '-s', SERIAL, *args], check=True, capture_output=True, timeout=25).stdout


def nodes():
    for _ in range(4):
        result = adb('shell', 'uiautomator', 'dump', '/sdcard/hub-driver.xml')
        if b'UI hierchary dumped' in result:
            return list(ET.fromstring(adb('shell', 'cat', '/sdcard/hub-driver.xml')).iter('node'))
        time.sleep(.5)
    raise AssertionError('El emulador no entregó una jerarquía actual')


def find(rows, label, *, field=False):
    matches = [node for node in rows if (
        node.get('content-desc') == label or node.get('text') == label
        or node.get('content-desc', '').startswith(label + ',')
    ) and (not field or node.get('class') == 'android.widget.EditText')]
    matches.sort(key=lambda node: node.get('content-desc') != label)
    return matches[0] if matches else None


def wait(label):
    for _ in range(10):
        row = find(nodes(), label)
        if row is not None:
            return row
        time.sleep(.5)
    raise AssertionError(f'No apareció {label}')


def tap(node):
    assert node.get('enabled') == 'true'
    left, top, right, bottom = map(int, re.findall(r'\d+', node.get('bounds')))
    assert right > left and bottom > top
    adb('shell', 'input', 'tap', str((left + right) // 2), str((top + bottom) // 2))


def click(label, *, scroll=False):
    for _ in range(6 if scroll else 1):
        row = find(nodes(), label)
        if row is not None:
            tap(row)
            return
        adb('shell', 'input', 'swipe', '1280', '2770', '1280', '500', '650')
    raise AssertionError(f'No está visible {label}')


def fill(label, value):
    row = find(nodes(), label, field=True)
    if row is not None and row.get('text') == value:
        return
    assert row is not None and not row.get('text'), f'{label} no está vacío'
    tap(row)
    adb('shell', 'input', 'text', value)
    adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')


def screenshot(name):
    (OUTPUT / name).write_bytes(adb('exec-out', 'screencap', '-p'))


def state():
    with urllib.request.urlopen('http://127.0.0.1:5100/__test__/state', timeout=10) as response:
        result = json.load(response)
    assert result['testing'] is True
    return result


def prepare():
    # ADB puede aceptar comandos antes de montar el almacenamiento e iniciar la UI.
    for _ in range(30):
        if adb('shell', 'getprop', 'sys.boot_completed').strip() == b'1':
            break
        time.sleep(1)
    else:
        raise AssertionError('Android no terminó de arrancar')
    state()  # El servidor debe identificarse como la fixture sintética.

    def send(path, body=None, *, token=None, method='POST'):
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        request = urllib.request.Request('http://127.0.0.1:5100' + path,
                                         data=json.dumps(body or {}).encode(), headers=headers, method=method)
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)

    send('/api/__test__/reset')
    send('/api/__test__/contract', {'available': True})
    auth = send('/api/auth/mobile-sync', {'clerk_token': 'existing-synthetic-hub', 'actor': 'merchant'})
    token = auth['data']['access_token']
    with urllib.request.urlopen('http://127.0.0.1:5100/api/v1/marketplace/categories', timeout=10) as response:
        category = json.load(response)['data'][0]['id']
    send('/api/v1/marketplace/merchant/onboarding', {
        'address': 'Calle sintetica Android 10', 'lat': 5.422, 'lng': -75.702,
        'category_ids': [category], 'business_hours': [{'weekday': 0, 'opens_at': '08:00', 'closes_at': '18:00'}],
    }, token=token, method='PUT')
    adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
    adb('shell', 'am', 'force-stop', 'host.exp.exponent')
    adb('shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', 'exp://127.0.0.1:8091', 'host.exp.exponent')
    wait('Activar marketplace')


def main():
    if '--fresh' in sys.argv:
        prepare()
    assert state()['dossiers'] == [], 'Requiere un escenario de QA sin expediente'
    rows = nodes()
    assert rows[0].get('package') == 'host.exp.exponent', 'Solo Expo Go de QA'
    if find(rows, 'Activar marketplace') is not None:
        click('Activar marketplace')
        wait('Nombre del comercio')
    if find(nodes(), 'Nombre legal') is None:
        click('Guardar y continuar', scroll=True)
    wait('Nombre legal')
    header = wait('velzia')
    assert int(re.findall(r'\d+', header.get('bounds'))[1]) > 60, 'Encabezado invade la barra del sistema'
    fill('Nombre legal', 'PersonaQA')
    fill('Identificación', '12345')
    print('Android: datos sintéticos listos; seleccionando archivos.', flush=True)
    for label in ('Adjuntar Documento de identidad', 'Adjuntar Tu selfie'):
        click(label)
        if find(nodes(), 'hub-sintetico.png') is None:
            click('Show roots')
            tap(wait('Downloads'))
        tap(wait('hub-sintetico.png'))
        wait('Nombre legal')
    screenshot('android-M03.png')
    print('Android: adjuntos seleccionados; enviando multipart.', flush=True)
    click('Guardar documentos y leer acuerdo')
    wait('Tu acuerdo.\nSin letra escondida.')
    print('Android: subida persistida y acuerdo visible.', flush=True)
    rows = nodes()
    assert not find(rows, 'Código de aceptación')
    screenshot('android-M04.png')
    click('He leído el acuerdo y acepto sus condiciones')
    click('Aceptar acuerdo y enviar solicitud')
    wait('Tu solicitud está recibida.')
    saved = state()
    assert saved['mail'] == []
    assert len(saved['dossiers']) == 1
    dossier = saved['dossiers'][0]
    assert dossier['accepted'] and dossier['status'] == 'pending'
    assert sorted(dossier['documents']) == ['identity', 'selfie']
    assert dossier['snapshot']['acceptance']['method'] == 'authenticated_session'
    assert saved['stores'][0]['published'] is False
    screenshot('android-M05.png')
    click('Descargar mi constancia', scroll=True)
    for _ in range(6):
        chooser = nodes()
        if any(node.get('package') == 'com.android.intentresolver' for node in chooser):
            break
        time.sleep(.5)
    else:
        raise AssertionError('No abrió el selector de compartir')
    screenshot('android-constancia.png')
    adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
    (OUTPUT / 'android-resultado.json').write_text(json.dumps({
        'synthetic_auth': True, 'native_picker': True, 'multipart_persisted': True,
        'authenticated_acceptance': True, 'unpublished_pending': True, 'share_sheet_opened_and_canceled': True,
    }, indent=2), encoding='utf8')
    print('Android QA: perfil, adjuntos reales, aceptación sin OTP y selector PDF aprobados.', flush=True)


if __name__ == '__main__':
    main()
