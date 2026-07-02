# pip install sphinx-markdown-builder
# pip install notedown

# build markdown first with: make markdown
# then run this script

import os
import shutil
import subprocess
import sys
from os.path import dirname, exists, join, realpath, relpath

script_path = realpath(__file__)
script_dir = dirname(script_path)
root = dirname(script_dir)
build = join(root, 'build')
markdown = join(build, 'markdown')
notebook = join(build, 'notebook')

if not exists(markdown):
	raise RuntimeError("Error: Run 'make markdown' first.")

if exists(notebook):
	shutil.rmtree(notebook)

for dirpath, _, filenames in os.walk(markdown):
	rel = relpath(dirpath, markdown)
	out_dir = notebook if rel == '.' else join(notebook, rel)
	os.makedirs(out_dir, exist_ok=True)

	for filename in filenames:
		name, ext = filename.rsplit('.', 1)
		if ext != "md":
			continue

		md_path = join(dirpath, filename)
		ipynb_path = join(out_dir, f"{name}.ipynb")
		result = subprocess.run(
			['notedown', md_path],
			capture_output=True,
			text=True,
			check=False,
		)
		if result.returncode != 0:
			if result.stderr:
				print(result.stderr, file=sys.stderr)
			sys.exit(result.returncode)

		with open(ipynb_path, 'w', encoding='utf-8') as f:
			f.write(result.stdout)

		print("Done:", join(rel, filename) if rel != '.' else filename)
