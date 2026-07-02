import os
import subprocess
import sys
import webbrowser
from difflib import get_close_matches
from functools import wraps
from os.path import join
from threading import Event, Thread
from time import sleep

from color import Colors, Styles, error, modify_text, success, warning

root = os.path.abspath(".")
shared = join(root, "shared")
version_file = join("shared", "project_version.txt")
index_file = join(root, "docs", "index.html")

class App:
	def __init__(self):
		self.procedures = {}
		self.configurations = {
			"default": None,
		}

	def configure(self, **kwargs):
		invalid = set(kwargs) - set(self.configurations)
		if invalid:
			raise ValueError(f"The followings are not valid configuration keys: {', '.join(invalid)}.")
		self.configurations.update(kwargs)

	def command(self, *cli_args):
		def util(f):
			@wraps(f)
			def g(*args, **kwargs):
				f(self, *args, **kwargs)
			self.procedures[g.__name__] = (g, cli_args)
			return g
		return util

	def run(self, args):
		if not args:
			if self.configurations["default"] is None:
				error("No argument is passed.")
				return
			command = self.configurations["default"]
			arg = ()
		elif len(args) > 2:
			error("No more than two args is required.")
			return
		else:
			command, *arg = args

		try:
			procedure, expected_args = self.get_command(command)
		except ValueError:
			return

		if not arg:
			try:
				procedure()
			except TypeError:
				error(f"{command!r} command requires an argument but none were given.")
			return

		arg = arg[0]
		if arg in expected_args:
			procedure(arg)
			return

		if not expected_args:
			error(f"{command!r} command takes no argument.")
			return

		match = self.find_similar(arg, expected_args)
		error(f"{command!r} command have no argument named {arg!r}.")
		if match is not None:
			error(f"Did you perhaps meant {match!r}?")

	@classmethod
	def find_similar(cls, name, pool):
		folded = {item.casefold(): item for item in pool}
		matches = get_close_matches(name.casefold(), folded, n=1, cutoff=0.6)
		return folded[matches[0]] if matches else None

	def get_command(self, name):
		try:
			return self.procedures[name]
		except KeyError:
			match = self.find_similar(name, self.procedures)
			error(f"No command named {name!r}.")
			if match is not None:
				error(f"Did you perhaps meant {match!r}?")
			raise ValueError()

	@classmethod
	def create_status_animation(cls, style, msg):
		def status_animation():
			style(msg, end="", flush=True)
			dot = 1
			while True:
				if dot > 3:
					style("\r" + msg + " " * dot + "\b" * dot, end="", flush=True)
					dot = 1
				style(".", end="", flush=True)
				dot += 1

				if event.is_set():
					style("\r" + " " * (len(msg) + dot - 1) + "\r", end="")
					break
				sleep(0.5)

		event = Event()
		t = Thread(daemon=True, target=status_animation)
		t.start()

		def finish():
			event.set()
			t.join()

		return finish

	@classmethod
	def call(cls, cmd, jobname):
		stop_animation = cls.create_status_animation(print, f"Building {jobname}")

		p = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

		stop_animation()

		if p.stderr:
			error(p.stderr.decode(), end="")
			warning(f"There were errors while building {jobname}.")
			return False

		success(f"Built {jobname}.")
		return True

app = App()
app.configure(default="help")

@app.command("release", "dev", "all")
def build(app, job="debug"):
	"""Builds the docs. Builds them in all available formats if [release] or [all] argument is given.
			* Increases the project version if [release] argument is given.
			* Opens the docs/index.html in browser if [dev] argument is given.
			* Moves them to where they are needed if [release] or [dev] argument is given."""

	if job == "release":
		version('patch')

	print("Starting the build process.")
	app.call("make html", "HTML")

	if job in ("release", "all"):
		app.call("make singlehtml", "HTML (single file)")
		app.call("make latexpdf", "PDF")  # TODO: this job never finishes because latexpdf waits for input on syntax errors
		app.call("make epub", "EPUB")

	if job in ("debug", "all"):
		return

	import move_documents
	if job == "dev":
		view()

@app.command()
def view(app):
	"Opens the docs/index.html in browser."
	webbrowser.open(index_file, new=0, autoraise=True)
	success("Opened the docs/index.html in browser.")

@app.command()
def checklinks(app):
	"Check the links and fix them manually."
	print("Checking the links.")
	if app.call("make linkcheck", "linkcheck"):
		import linkfix

@app.command("major", "minor", "patch", "downgrade")
def version(app, field="display"):
	"""Upgrades or downgrades the project version with respect to the specified argument ([major], [minor], [patch] or [downgrade]).
			* Displays the current version if no argument is passed."""
	with open(version_file, "r") as f:
		versions = [line.rstrip("\n") for line in f]

	if field == "display":
		print("Project version:", versions[-1])
		return

	if field == "downgrade":
		if len(versions) == 1:
			error("Can't downgrade when there is a single recorded version.")
			return
		versions.pop()
		success(f"Downgraded the version to {versions[-1]}.")
	else:
		parts = list(map(int, versions[-1].split(".")))
		index = ("major", "minor", "patch").index(field)

		parts[index] += 1
		for i in range(index + 1, 3):
			parts[i] = 0
		new_version = ".".join(map(str, parts))
		versions.append(new_version)
		success(f"Upgraded the version to {new_version}.")

	with open(version_file, "w") as f:
		f.write("\n".join(versions))

def highlight_arguments(procedure):
	doc = procedure[0].__doc__
	words = tuple(f"[{x}]" for x in procedure[1])
	return modify_text(doc, words=words, color=Styles.UNDERLINE + Colors.CYAN, replacement_rule=lambda x: x[1:-1])

@app.command(*app.procedures, "help")
def help(app, method=None):
	"""Displays a help message for the given argument."""
	if method is None:
		print("Valid arguments for the application:\n")
		for name in app.procedures:
			print(f"- {name:<20}" + highlight_arguments(app.procedures[name]))
			print()
	else:
		print(f"{method}:", highlight_arguments(app.procedures[method]))

if __name__ == "__main__":
	try:
		app.run(sys.argv[1:])
	except KeyboardInterrupt:
		print()
		warning("Received CTRL+C, shutting down.")
else:
	raise ImportError("This file is not supposed to be imported.")
