#!/usr/bin/env bash
# Render every PlantUML diagram of the thesis to PNG.
# Usage: bash docs/template-datn/scripts/render-diagrams.sh
# Set PLANTUML_JAR to override the jar location.
set -euo pipefail

BOOK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC_DIR="$BOOK_DIR/diagrams/src"

if [[ -z "${PLANTUML_JAR:-}" ]]; then
  PLANTUML_JAR="$(ls -d "$HOME"/.vscode/extensions/jebbs.plantuml-*/plantuml.jar 2>/dev/null | tail -n 1 || true)"
fi
if [[ -z "${PLANTUML_JAR:-}" || ! -f "$PLANTUML_JAR" ]]; then
  echo "plantuml.jar not found. Install the VS Code extension jebbs.plantuml or set PLANTUML_JAR." >&2
  exit 1
fi

cd "$SRC_DIR"
java -Djava.awt.headless=true -jar "$PLANTUML_JAR" -charset UTF-8 -failfast2 -tpng -o ../out h*.puml
echo "Rendered $(ls h*.puml | wc -l | tr -d ' ') diagrams into diagrams/out"
