"""Build a small GPL modification of the same TMDb helper the repository ships."""
import argparse
import hashlib
import io
import tempfile
import urllib.request
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1] / 'integrations/tmdb_helper'
ADDON = 'plugin.video.tmdb.bingie.helper'
VERSION = '1.0.3.5'
SOURCE = ('https://raw.githubusercontent.com/matke-84/repository.bingie/'
          '17b28087ea7113e9f02bd3709b0d7a92c39f8614/omega/'
          f'{ADDON}/{ADDON}-1.0.3.zip')
SHA256 = 'c3a6edc8c20d8e2324dfa60bfaf397d3ab8d2178bb1f5b2f36d64a4f3ac68288'
ITEMS = f'{ADDON}/resources/tmdbbingiehelper/lib/items/'


def replace_once(data, old, new):
    if data.count(old) != 1:
        raise ValueError('Unexpected upstream source')
    return data.replace(old, new)


def patch_container(source):
    # Keep the default item builder, including the original program paths,
    # profile filters, library integration, context menu and watched status.
    source = replace_once(source, '                items = self.get_items(**self.params)', '''\
                directory = not items_only and build_items and isinstance(self.handle, int) and self.handle >= 0
                if directory:
                    from tmdbbingiehelper.lib.items.grid_order import get_items
                    items = get_items(self)
                else:
                    items = self.get_items(**self.params)''')
    source = replace_once(source, '        addDirectoryItems(self.handle, [(li.get_url(), li.get_listitem(), li.is_folder) for li in items if li])',
                          '        from tmdbbingiehelper.lib.items.tv_info import directory_items\n'
                          '        addDirectoryItems(self.handle, directory_items(self, items))')
    source = replace_once(source, '        endOfDirectory(self.handle, updateListing=self.update_listing)',
                          '        from tmdbbingiehelper.lib.items.tv_info import cache_to_disc\n'
                          '        endOfDirectory(self.handle, updateListing=self.update_listing, '
                          'cacheToDisc=cache_to_disc(self))')
    # A failed chart read can return no rows. End real Kodi requests even
    # when the provider has not assigned a category or content type yet.
    source = replace_once(source, '            if not items:\n                return', """\
            if not items:
                if directory:
                    self.finish_container()
                return""")
    source = replace_once(source, 'setPluginCategory(self.handle, self.plugin_category)',
                          "setPluginCategory(self.handle, self.plugin_category or '')")
    source = replace_once(source, 'setContent(self.handle, self.container_content)',
                          "setContent(self.handle, self.container_content or '')")
    return replace_once(source, '            li.infoproperties.update(self.property_params or {})', '''\
            li.infoproperties.update(self.property_params or {})
            if 'Bingie.Rating' in li.infoproperties:
                li.infolabels['rating'] = float(li.infoproperties['Bingie.Rating'])
                li.infolabels['votes'] = int(li.infoproperties.get('Bingie.Votes') or 0)''')


def patch_up_next(source):
    return replace_once(source, '            items = list(items) if items else []', """\
            if kwargs.get('bingie_preview') == '1' and items:
                from itertools import islice
                items = islice(items, 1)
            items = list(items) if items else []""")


def files(data):
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('Expected the pinned Matke helper 1.0.3 ZIP')
    with ZipFile(io.BytesIO(data)) as archive:
        contents = {entry.filename: archive.read(entry) for entry in archive.infolist() if not entry.is_dir()}
    addon = f'{ADDON}/addon.xml'
    xml = replace_once(contents[addon].decode(), 'version="1.0.3"', f'version="{VERSION}"')
    xml = replace_once(xml, 'provider-name="jurialmunkey,matke"', 'provider-name="jurialmunkey,matke,glasgowm148"')
    xml = replace_once(xml, '  <website>', '  <source>https://github.com/glasgowm148/bingie-companion/tree/'
                       f'tmdb-helper-v{VERSION}/integrations/tmdb_helper</source>\n  <website>')
    contents[addon] = xml.encode()
    target = ITEMS + 'container.py'
    contents[target] = patch_container(contents[target].decode()).encode()
    # Kodi applies a skin's <content limit="1"> after the helper has
    # built every episode. Bound only the info dialog's fallback generator.
    trakt = f'{ADDON}/resources/tmdbbingiehelper/lib/api/trakt/lists.py'
    contents[trakt] = patch_up_next(contents[trakt].decode()).encode()
    router = ITEMS + 'router.py'
    contents[router] = replace_once(contents[router].decode(), '    def run(self):', """    def run(self):
        if self.handle == -1:
            from tmdbbingiehelper.lib.items.tv_info import open_info
            if open_info(self.params):
                return""").encode()
    for name in ('grid_order.py', 'tv_info.py'):
        contents[ITEMS + name] = (ROOT / name).read_bytes()
    contents[ADDON + '/BINGIE-CHANGES.md'] = (ROOT / 'README.md').read_bytes()
    return contents


def build(data, output):
    contents = files(data)
    output.mkdir(parents=True, exist_ok=True)
    package = output / f'{ADDON}-{VERSION}.zip'
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        path = Path(tmp) / package.name
        with ZipFile(path, 'w') as archive:
            for name, body in sorted(contents.items()):
                entry = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
                entry.compress_type = ZIP_DEFLATED
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, body)
        if package.exists() and package.read_bytes() != path.read_bytes():
            raise ValueError('Version already built with different contents')
        path.replace(package)
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    package.with_suffix('.zip.sha256').write_text(f'{digest}  {package.name}\n', encoding='ascii')
    return package


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', type=Path, help='Existing unmodified 1.0.3 ZIP')
    parser.add_argument('--output', type=Path, default=ROOT.parents[1] / 'dist')
    args = parser.parse_args()
    if args.upstream:
        source = args.upstream.read_bytes()
    else:
        with urllib.request.urlopen(SOURCE, timeout=45) as response:
            source = response.read()
    print(build(source, args.output))
