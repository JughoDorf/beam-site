"""Check staged website links and public download metadata before Pages deployment."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import json
import re

root = Path(__file__).resolve().parents[1]
beam2pk_repo = 'https://github.com/JughoDorf/Beam2PK'
beam2pk_install = beam2pk_repo + '/blob/main/docs/install.md'
beam2pk_version = '0.21.0'
beam2pk_sha = 'a2c9701a9fc3a148b17f83fbcfa6489071cde4eaeecaf89886a5bcc026be710a'
beam2pk_release = beam2pk_repo + '/releases/tag/v' + beam2pk_version
beam2pk_links = {beam2pk_repo, beam2pk_install, beam2pk_install + '#update', beam2pk_release,
                 beam2pk_repo + '/blob/main/docs/wireguard.md', beam2pk_repo + '/blob/main/docs/smart-vpn.md',
                 beam2pk_repo + '/blob/main/signing/README.md'}
beam2pk_files = {'beam2pk-linux-' + arch + '.tar.gz' for arch in ('arm64', 'arm', 'mipsle', 'mips')}
beam2pk_files.update({'checksums.txt', 'checksums.sig'})
beam2pk_downloads = {beam2pk_repo + '/releases/download/v' + beam2pk_version + '/' + name for name in beam2pk_files}
beam2pk_links.update(beam2pk_downloads)
mods = json.loads((root/'mods-downloads.json').read_text(encoding='utf-8'))
outlast_credit = 'https://www.nexusmods.com/outlast/mods/149'
mod_links = {
    outlast_credit,
    'https://www.nexusmods.com/liesofp/mods/554',
    'https://www.virustotal.com/gui/file/' + mods['files'][0]['sha256'],
    'https://github.com/JughoDorf/lies-of-p-lan-coop/tree/ba4bb07687cd663a66e1313721c8727d523e47bd',
}

class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(); self.ids = set(); self.links = []
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if data.get('id'):
            assert data['id'] not in self.ids, 'Duplicate id: ' + data['id']
            self.ids.add(data['id'])
        for name in ['href', 'src']:
            if data.get(name): self.links.append(data[name])

pages = {path.name: Page(path.read_text(encoding='utf-8')) for path in root.glob('*.html')}
for filename, page in pages.items():
    for link in page.links:
        url = urlsplit(link)
        if url.scheme or url.netloc:
            if filename == 'anr.html' and link == 'https://github.com/apex-compute/ANR/releases':
                continue
            if filename == 'sources.html' and link == outlast_credit:
                continue
            if filename == 'mods.html' and link in mod_links:
                continue
            if filename in {'index.html', 'sources.html', 'beam2pk.html'} and link in beam2pk_links:
                continue
            assert url.scheme == 'https' and url.netloc == 'github.com', link
            assert url.path.startswith('/JughoDorf/beam-site'), 'Unexpected repository: ' + link
            continue
        path = root / unquote(url.path or filename)
        if path.is_dir(): path = path / 'index.html'
        assert path.exists(), (filename, link)
        assert path.resolve().is_relative_to(root), 'Outside website: ' + link
        if url.fragment and path.suffix == '.html':
            assert url.fragment in pages[path.name].ids, (filename, link)

metadata = json.loads((root/'downloads.json').read_text(encoding='utf-8'))
assert len(metadata['files']) == 6
assert 'release_preparation' not in metadata
stable = metadata['stable']
assert stable['version'] == '2.5.5' and stable['status'] == 'stable'
assert stable['windows_version'] == '2.5.5' and stable['android_version'] == '2.5.5'
assert stable['android_version_code'] == 19 and stable['android_min_sdk'] == 26
assert stable['android_abis'] == ['arm64-v8a', 'armeabi-v7a', 'x86_64']
assert stable['module_version'] == '0.1.6'
assert stable['server_version'] == '2.5.5' and stable['client_version'] == '2.5.5' and stable['ui_only'] is False
assert stable['brand'] == 'Project Beam' and stable['application'] == 'Beam'
assert stable['wan_video_tested'] is False
assert re.fullmatch(r'[a-f0-9]{40}', stable['source_base_commit'])
assert len(set(stable['sources'])) == 3
stable_sources = [x for x in metadata['sources'] if x['name'] in stable['sources']]
assert len(stable_sources) == 3
for item in stable_sources:
    module = item['name'].startswith('BeamConnect-')
    android = item['name'].startswith('Beam-Android-')
    if module:
        assert item['source_commit'] == stable['module_source_commit']
    elif android:
        assert item['source_base_commit'] == stable['android_source_base_commit']
    else:
        assert item['source_base_commit'] == stable['source_base_commit']
    assert item['tag'] == (stable['module_tag'] if module else stable['android_tag'] if android else stable['tag'])
    assert item['file_count'] > 100
assert set(x['name'] for x in stable_sources) == {'Beam-Windows-2.5.5-source.tar.gz','Beam-Android-2.5.5-source.tar.gz','BeamConnect-0.1.6-source.tar.gz'}
preview = metadata['preview']
assert preview['status'] == 'prerelease' and preview['wan_video_tested'] is False
assert len(preview['files']) == 10 and len(preview['sources']) == 3
assert re.fullmatch(r'[a-f0-9]{40}', preview['source_commit'])
assert preview['release_url'] == 'https://github.com/JughoDorf/beam-site/releases/tag/' + preview['tag']
current = metadata['files'] + preview['files'] + preview['sources'] + stable_sources
assert len({item['name'] for item in current}) == len(current)
for item in current:
    assert re.fullmatch(r'[a-f0-9]{64}', item['sha256']), item['name']
    assert item['bytes'] > 1000000, item['name']
    assert item['url'].startswith('https://github.com/JughoDorf/beam-site/releases/download/'), item['name']
    assert item['url'].endswith('/'+item['name']), item['name']
    assert item['url'].split('/')[-2] == item['tag'], item['name']
known_downloads = {item['url'] for item in current}
known_downloads.update(item['url'] for item in metadata['sources'] if 'url' in item)
known_downloads.update('https://github.com/JughoDorf/beam-site/releases/download/' + item['tag'] + '/SHA256SUMS.txt' for item in current)
known_downloads.update([preview['instructions_url'], stable['instructions_url'], stable['checksums_url'],
    'https://github.com/JughoDorf/beam-site/releases/download/v2.4.0/INSTALL-BEAM-ru.md'])
panel = json.loads((root/'beam2pk-downloads.json').read_text(encoding='utf-8'))
assert panel['version'] == beam2pk_version and panel['release'] == beam2pk_release
assert len(panel['files']) == len(beam2pk_files) + 1
assert {item['name'] for item in panel['files']} == beam2pk_files | {'install.sh'}
for item in panel['files']:
    assert item['url'] == beam2pk_repo + '/releases/download/v' + beam2pk_version + '/' + item['name']
    assert re.fullmatch(r'[0-9a-f]{64}', item['sha256']) and item['size'] > 0
    if item['name'] == 'install.sh':
        assert item['sha256'] == beam2pk_sha
    else:
        assert item['url'] in beam2pk_downloads and item['url'] not in known_downloads
        known_downloads.add(item['url'])
dns = json.loads((root/'beamdns-downloads.json').read_text(encoding='utf-8'))
assert dns['product'] == 'BeamDNS' and dns['brand'] == 'Project Beam'
assert dns['status'] == 'beta' and dns['version'] == '0.11.0-beta.1'
assert dns['tag'] == 'beamdns-v0.11.0-beta.1' and dns['signed'] is False
assert len(dns['files']) == 8 and len({x['name'] for x in dns['files']}) == 8
for item in dns['files']:
    assert item['tag'] == dns['tag'] and item['bytes'] > 0
    assert re.fullmatch(r'[a-f0-9]{64}', item['sha256']), item['name']
    assert item['url'] == 'https://github.com/JughoDorf/beam-site/releases/download/' + dns['tag'] + '/' + item['name']
known_downloads.update(item['url'] for item in dns['files'])
dns_installer = next(x for x in dns['files'] if x['name'].endswith('.exe'))
assert dns_installer['name'] == 'BeamDNS-Setup-0.11.0-beta.1-win-x64.exe' and dns_installer['bytes'] == 5579264
assert dns_installer['url'] in (root/'beamdns.html').read_text(encoding='utf-8')
assert mods['product'] == 'Lies of P LAN Co-op' and mods['status'] == 'prerelease'
assert mods['version'] == '1.1.3-beta'
assert mods['tag'] == 'lies-of-p-v' + mods['version'] and mods['protocol'] == 140
assert len(mods['files']) == 1
mod_file = mods['files'][0]
assert mod_file['name'] == 'LiesOfP-LAN-Coop-Latest.zip' and mod_file['bytes'] == 59101006
assert re.fullmatch(r'[a-f0-9]{64}', mod_file['sha256'])
assert mod_file['url'] == 'https://github.com/JughoDorf/beam-site/releases/download/' + mods['tag'] + '/' + mod_file['name']
assert mod_file['url'] in pages['mods.html'].links and mod_file['url'] not in known_downloads
assert mod_links.issubset(pages['mods.html'].links)
mods_page = (root/'mods.html').read_text(encoding='utf-8')
assert f"<code>{mod_file['sha256']}</code>" in mods_page
assert f"Скачать {mods['version']} · ZIP" in mods_page
known_downloads.add(mod_file['url'])
outlast_base = 'https://github.com/JughoDorf/beam-site/releases/download/outlast-coop-v0.1.1-beta/'
outlast_files = {outlast_base + name for name in (
    'ProjectBeam-Outlast-LAN-Coop-0.1.1.zip',
    'ProjectBeam-Outlast2-LAN-Coop-0.1.1.zip',
    'ProjectBeam-Outlast-Coop-0.1.1-Source.zip',
)}
assert outlast_files.issubset(pages['mods.html'].links)
known_downloads.update(outlast_files)
light = json.loads((root / 'beamlight-downloads.json').read_text(encoding='utf-8'))
assert light['application'] == 'Beamlight' and re.fullmatch(r'beamlight-[0-9a-f]{8}', light['tag'])
light_files = {item['name']: item for item in light['files']}
assert set(light_files) == {'Beamlight.exe', 'Beamlight.zip', 'ThirdParty.txt', 'SHA256SUMS.txt'}
assert light['tag'] == 'beamlight-' + light_files['Beamlight.exe']['sha256'][:8]
for name, item in light_files.items():
    assert item['url'] == 'https://github.com/JughoDorf/beam-site/releases/download/' + light['tag'] + '/' + name
    assert re.fullmatch('[0-9a-f]{64}', item['sha256']) and item['bytes'] > 0
    assert item['url'] not in known_downloads
    assert item['url'] in pages['sources.html' if name == 'ThirdParty.txt' else 'beamlight.html'].links
    known_downloads.add(item['url'])
assert light_files['Beamlight.zip']['url'] in pages['index.html'].links
assert all('beamlight.html' in page.links for page in pages.values())
assert 'beamlight' in pages['index.html'].ids and 'beamlight' in pages['sources.html'].ids
anr = json.loads((root / 'anr-downloads.json').read_text(encoding='utf-8'))
assert anr['application'] == 'Beam ANR Manager'
assert anr['tag'] == 'anr-manager-v' + anr['version']
assert re.fullmatch(r'\d+\.\d+\.\d+', anr['version'])
anr_version = anr['version'].removesuffix('.0')
anr_exe = f'Beam-ANR-Manager-{anr_version}.exe'
anr_zip = f'Beam-ANR-Manager-{anr_version}-portable.zip'
anr_files = {item['name']: item for item in anr['files']}
assert len(anr['files']) == 4 and set(anr_files) == {anr_exe, anr_zip, 'SHA256SUMS.txt', 'ThirdParty.txt'}
for name, item in anr_files.items():
    assert item['url'] == 'https://github.com/JughoDorf/beam-site/releases/download/' + anr['tag'] + '/' + name
    assert re.fullmatch(r'[0-9a-f]{64}', item['sha256']) and item['bytes'] > 0
    assert item['url'] in pages['anr.html'].links and item['url'] not in known_downloads
    if name.endswith('.txt'):
        assert item['url'] in pages['sources.html'].links
    known_downloads.add(item['url'])
assert anr_files[anr_exe]['url'] in pages['index.html'].links
assert anr_files[anr_exe]['sha256'] in (root/'anr.html').read_text(encoding='utf-8')
assert all('anr.html' in page.links for page in pages.values())
assert all('anr' in pages[name].ids for name in ('index.html','sources.html'))
assert set(pages) == {'index.html', 'anr.html', 'beamlight.html', 'beam.html', 'beamdns.html', 'beam2pk.html', 'sources.html', 'mods.html'}
assert all('mods.html' in page.links for page in pages.values())
assert all('beam2pk.html' in page.links for name, page in pages.items() if name != 'beam2pk.html')
assert 'beam2pk' in pages['index.html'].ids and 'beam2pk' in pages['sources.html'].ids
assert 'assets/beam2pk/mark.svg' in pages['index.html'].links
quick = (root/'beam2pk.html').read_text(encoding='utf-8')
command = re.findall(r'<code id="bpk-command"[^>]*>([^<]+)</code>', quick)
assert len(command) == 1 and 'SHA256_TO_FILL' not in quick
assert re.fullmatch(
    re.escape("""(set -e; f=$(mktemp); trap 'rm -f "$f"' EXIT; curl -qfsSL --proto =https -o "$f" """ +
              beam2pk_repo + '/releases/download/') +
    re.escape('v' + beam2pk_version + '/install.sh; echo "' + beam2pk_sha) +
    re.escape('  $f" | sha256sum -c -; /opt/bin/sh "$f" --quick)'), command[0]
), 'Unexpected Beam2PK command or missing SHA-256'
assert re.fullmatch(r'[0-9a-f]{64}', beam2pk_sha)
assert beam2pk_downloads.issubset(pages['beam2pk.html'].links)
assert {'assets/beam2pk/mobile.png', 'assets/beam2pk/sharing.png'}.issubset(pages['beam2pk.html'].links)
assert 'beam2pk.html#install' in pages['index.html'].links
assert beam2pk_install + '#update' in pages['beam2pk.html'].links
for filename in ('index.html', 'beam2pk.html'):
    assert 'Версия ' + beam2pk_version + '</span>' in (root/filename).read_text(encoding='utf-8')
for filename in ('sources.html', 'beam2pk.html'):
    assert {beam2pk_repo, beam2pk_install, beam2pk_release}.issubset(pages[filename].links), filename
assert 'Project Beam — программы' in (root/'index.html').read_text(encoding='utf-8')
assert 'BeamSetup-2.5.5.exe' in (root/'beam.html').read_text(encoding='utf-8')
for filename, page in pages.items():
    for link in page.links:
        if '/releases/download/' in link:
            assert link in known_downloads, (filename, 'Missing download metadata', link)
preview_prefix = 'https://github.com/JughoDorf/beam-site/releases/download/' + preview['tag'] + '/'
assert preview['checksums_url'] == preview_prefix + 'SHA256SUMS.txt'
assert preview['instructions_url'] == preview_prefix + 'INSTALL-EASYTIER-ru.md'
assert set(x['name'] for x in preview['files']) == {
    'BeamServerSetup-2.2.1.exe', 'BeamClientSetup-2.2.1.exe', 'BeamSetup-2.2.1.exe',
    'BeamEasyTierSetup-0.1.4.exe', 'BeamEasyTier-0.1.4-windows-x64.zip',
    *('BeamAndroid-2.2.1-' + abi + '.apk' for abi in ['arm32','arm64','universal','x86','x86_64'])}
assert set(x['name'] for x in preview['sources']) == {
    'Beam-Windows-2.2.1-source.tar.gz', 'Beam-Android-2.2.1-source.tar.gz', 'BeamEasyTier-0.1.4-source.tar.gz'}
assert set(x['name'] for x in metadata['files']) == {
    'BeamSetup-2.5.5.exe', 'BeamServerSetup-2.5.5.exe', 'BeamClientSetup-2.5.5.exe',
    'BeamConnectSetup-0.1.6.exe', 'BeamConnect-0.1.6-windows-x64.zip',
    'BeamAndroid-2.5.5-universal.apk'}
previous_windows = {x["name"] for x in metadata["historical_files"] if x["tag"] == "v2.5.4"}
assert previous_windows == {"BeamSetup-2.5.4.exe", "BeamClientSetup-2.5.4.exe", "BeamServerSetup-2.5.4.exe"}
windows = [x for x in metadata["files"] if x["tag"] == stable["tag"]]
assert len(windows) == 3 and all(x["name"].endswith("-" + stable["windows_version"] + ".exe") for x in windows)
assert all(x["url"] in pages["beam.html"].links for x in windows)
android_file = next(x for x in metadata["files"] if x["name"] == "BeamAndroid-2.5.5-universal.apk")
assert android_file["tag"] == stable["android_tag"] == "android-v2.5.5"
assert android_file["url"] in pages["beam.html"].links
assert any(x["name"] == "BeamAndroid-2.5.0-universal.apk" for x in metadata["historical_files"])
assert "android-reinstall" in pages["beam.html"].ids
android_html = (root / "beam.html").read_text(encoding="utf-8").split('data-product="android"', 1)[1].split('</article>', 1)[0]
assert 'aria-describedby="android-reinstall"' in android_html
assert android_html.index("С версий 2.5.2 и 2.5.4 можно обновиться без удаления") < android_html.index(android_file["url"])
assert '2.5.0 и более ранних' in android_html
assert any(x["name"] == "BeamAndroid-2.5.2-universal.apk" for x in metadata["historical_files"])
assert any(x["name"] == "BeamAndroid-2.5.4-universal.apk" for x in metadata["historical_files"])
assert 'android-upgrade' in pages['beam.html'].ids
assert "android-variant" not in pages["beam.html"].ids
assert stable["android_checksums_url"] in pages["beam.html"].links
assert any(x["name"] == "BeamAndroid-2.4.0-universal.apk" for x in metadata["historical_files"])
assert 'JughoDorf/Beam/releases/'  not in (root/'index.html').read_text(encoding='utf-8')
catalog = (root/'easytier-nodes.txt').read_text(encoding='ascii')
nodes = catalog.split()
assert len(catalog.encode("ascii")) <= 65536 and 2 <= len(nodes) <= 256 and len(set(nodes)) == len(nodes)
for node in nodes:
    address = urlsplit(node)
    assert address.scheme in ('tcp', 'udp') and address.hostname and address.port
    assert address.path == '' and not address.username and not address.password
    assert '.' in address.hostname and not address.hostname.endswith('.local')
    assert not re.fullmatch(r'[0-9.]+', address.hostname)
    assert 1 <= address.port <= 65535
assert 'public.easytier.cn' not in nodes
print('PASS: eight pages, ANR Manager and Beamlight files, Beam2PK links, app and mod downloads, source links and SHA-256')
