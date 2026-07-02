import json
import sys
from os.path import dirname, join, realpath

from color import error, success, warning

file = realpath(__file__)
base = dirname(dirname(file))
source = join(base, "source")
linkcheck_build = join(base, "build", "linkcheck")
output_file = join(linkcheck_build, "output.json")

try:
	with open(output_file, 'r', encoding='utf-8') as f:
		# sphinx produces multiple records instead of a list of records for broken links
		records = [json.loads(line) for line in f if line.strip()]
except FileNotFoundError:
	error("ERROR: Run 'make linkcheck' first.")
	sys.exit(1)

warning("If you do a mistake while replacing the urls you can just terminate the script before it ends (CTRL + C).\n")

cached_replacements = {}
replacements = []
broken = 0

for record in records:
	status = record['status']
	uri = record['uri']

	if status == "working":
		continue
	if status == "unchecked":
		continue
	if status == "ignored":
		continue
	if status == "redirected":
		if record['code'] != 301:
			continue
		replace_with = record['info']
	elif status == "broken":
		try:
			replace_with = cached_replacements[uri]
		except KeyError:
			broken += 1
			print("File:\t" + record['filename'])
			print("url:\t" + uri)
			replace_with = input("The above url is broken, what do you want to change it with? You can also pass this question if you want to do nothing.\n > ")
			if replace_with and not replace_with.isspace():
				cached_replacements[uri] = replace_with
				success("Replaced the link.\n\n")
			else:
				warning("Passing.\n\n")
				continue
	else:
		raise ValueError(f"Unknown status for URL {uri!r}: {status!r}")

	if replace_with == '.':
		continue

	replacements.append((record, replace_with))

if broken == 0:
	success("All links are uptodate, not any broken links.")
elif not replacements:
	success(f"Didn't change any links out of {broken} broken ones.")
else:
	warning("Make sure you made no mistake and press Enter to proceed.")
	input()
	success(f"Changed {len(replacements)}/{broken} broken links.")

for record, replacement in replacements:
	rst_file = join(source, record['filename'])
	uri = record['uri']

	with open(rst_file, 'r', encoding="utf-8") as f:
		data = f.read()

	if uri not in data:
		alternative_uri = uri.split(":", 1)[0]
		if alternative_uri not in data:
			warning(f"WARNING: Can't find the URL {uri!r} in file {rst_file}:{record['lineno']}. Might be about a :target: directive.")
			continue
		uri = alternative_uri

	data = data.replace(uri, replacement)

	if uri.startswith("_images") or uri.startswith("/images"):
		data = "\n".join(line for line in data.split("\n") if ":target:" not in line)

	with open(rst_file, 'w', encoding="utf-8") as f:
		f.write(data)
