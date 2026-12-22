#!/usr/bin/env bash
# Render every PlantUML source in src/ to the thesis folder Hinhve/so-do (needs Java and the jebbs.plantuml jar).
set -euo pipefail
cd "$(dirname "$0")/src"
JAR="${PLANTUML_JAR:-$(ls ~/.vscode/extensions/jebbs.plantuml-*/plantuml.jar | head -1)}"
java -Djava.awt.headless=true -jar "$JAR" -charset UTF-8 -tpng -o ../../../SOICT_DATN_Application_VIE_Template/Hinhve/so-do [!_]*.puml
