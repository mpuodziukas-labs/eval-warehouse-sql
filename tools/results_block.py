"""Prints the README output block: the evaluate.py report inside a code fence."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import evaluate

sys.stdout.write("```\n" + evaluate.report() + "```\n")
