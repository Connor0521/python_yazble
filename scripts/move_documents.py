import os
import shutil
import sys
from os.path import dirname, exists, join, realpath

from color import error, success, warning

script_path = realpath(__file__)
script_dir = dirname(script_path)
root = dirname(script_dir)
build = join(root, 'build')
target = join(build, 'html')
docs = join(root, 'docs')

def check_dir(path, hint=""):
	if not os.path.isdir(path):
		error(f"ERROR: '{path}' directory is not found. Can't copy files.\n" + hint)
		sys.exit(1)

check_dir(build, "Hint: Are you sure you built the docs as described in BUILDING.md?")
check_dir(target, "Hint: Are you sure you built the HTML files as described in BUILDING.md?")
check_dir(docs, "Hint: Did you clone the repository succesfully?")

project = 'Yazbel Python Belgeleri'

epub_file = join(build, 'epub', f'{project}.epub')
pdf_file = join(build, 'latex', f'{project.replace(" ", "").lower()}.pdf')
html_file = join(build, 'singlehtml', 'index.html')

output_name = 'YazbelPythonProgramlamaDiliBelgeleri'
artifacts = (
	(html_file, "HTML (single file)"),
	(pdf_file, "PDF"),
	(epub_file, "EPUB"),
)

for src_path, file_type in artifacts:
	ext = src_path.rsplit('.', 1)[1]
	target_name = f"{output_name}.{ext}"
	dest_path = join(target, target_name)
	try:
		shutil.copy2(src_path, dest_path)
	except FileNotFoundError:
		warning(f"Passing {file_type} file since it is not found in the build directory. Preserving the old {file_type} file instead.")
		try:
			shutil.copy2(join(docs, target_name), dest_path)
		except FileNotFoundError:
			error(f"ERROR: Couldn't find the old {file_type} file.\nHint: Did you perhaps delete the files that were in the docs directory?")
			sys.exit(1)
	else:
		print(f"Copied {file_type} file to the docs directory.")

if exists(docs):
	shutil.rmtree(docs)

shutil.copytree(target, docs, copy_function=shutil.copy2)
print("Copied the hosted HTML files to the docs directory.")
success("Successfully copied the required files.")
