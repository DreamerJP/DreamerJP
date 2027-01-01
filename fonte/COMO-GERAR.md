# Imagens do perfil

- Textos e `README.md`: `python fonte/textos.py`. Nomes, frases, links e ordem dos projetos ficam no início dos grupos, em `GRUPOS`.
- Planetas: `node fonte/planetas.mjs`. A cena vem do repositório `dreamerjp.github.io`, na pasta ao lado; outro local é informado como argumento.
- O `README.md` é gerado: alteração feita direto nele se perde na próxima execução.
- Botões: a superfície vem de `fonte/peles/`, recortada por `fonte/planetas.py`.
- O topo (`topo/`) não é gerado por estes programas.

Requisitos: Python 3.13 com `pip install pillow uharfbuzz`, Node 26, Chrome e ffmpeg com `libaom-av1`.

Baixado para `.cache`, que pode ser apagada: three 0.188.0 e esbuild 0.28.2 (npm), fontes Fraunces e Inter (Google Fonts).
