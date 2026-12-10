# Auditoria de reconstrução temporal do DQXI S no Android

## Ambiente e reprodução

Base pública `28310ff93c7c558743549a082772f21382fb0744`. Laboratório privado `024be552bb97b11c40e1bead48dcda36dae48aea`, consultado pelo conector GitHub. Nenhuma imagem, binário ou telemetria do jogo foi usada como entrada dos testes de imagem.

- COMPROVADO_TESTE — Debian 13 x86-64, Python 3, GCC. Na base, `PYTHONDONTWRITEBYTECODE=1 python3 -B -I -m unittest discover -s sgsr2/tests -p 'test_*.py' -v` concluiu 66 testes. Inicialmente sem leitores Android independentes no PATH, o que desativa verificações internas mesmo com “OK”.
- COMPROVADO_TESTE — Quatro módulos (convert, activate, upscale e RCAS) compilados com `glslangValidator -V --target-env vulkan1.1` e validados com `spirv-val --target-env vulkan1.1`. Mesa 25.0.7, lavapipe LLVM 19.1.7, Vulkan 1.4.305. Ferramentas Debian extraídas em diretório do usuário. Tempos de lavapipe não representam a GPU do telefone.
