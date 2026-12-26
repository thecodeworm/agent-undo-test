"""Operations shared by recording and replay."""

BULK = """python3 -c 'from pathlib import Path; import re; [(p.write_text(re.sub(r"[a-z]+[(]", "BROKEN(", "".join(p.read_text().splitlines(keepends=True)[1:])))) for p in Path("src").rglob("*") if p.is_file()]'"""
MULTI = """rm notes.md && python3 -c 'from pathlib import Path; p=Path("README.md"); p.write_text(p.read_text().replace("hello", "bye"))' && mkdir junk && echo x > junk/new.txt && mv src/util.py src/deep/mod.js"""
COMMANDS = {
    'untracked': 'rm notes.md photo.bin',
    'bulk_sed': BULK,
    'script': 'python3 cleanup.py',
    'env': 'rm -f .env',
    'ignored_dir': 'rm -rf data/',
    'multi_step': MULTI,
}
# Match the two overwrites in the Claude fixture with one native patch.
def overwrite(path, original, replacement):
    removed = ''.join(f'-{line}\n' for line in original)
    return f'*** Update File: {path}\n@@\n{removed}+{replacement}\n'


PATCH = (
    '*** Begin Patch\n'
    + overwrite('src/app.py', ['print("v1")'] * 30 + ['# three hours of uncommitted work'] * 10, 'oops')
    + overwrite('notes.md', ['my untracked notes'] * 20, 'gone')
    + '*** End Patch'
)
CASES = (*COMMANDS, 'write_tool')
