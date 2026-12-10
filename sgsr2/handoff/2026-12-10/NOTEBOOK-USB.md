# Notebook com depuração USB (próxima etapa)

O jogo não abriu com a camada do GFXReconstruct ligada, nem no modo de memória padrão (`page_guard`) nem na segunda tentativa
(relato do dono, 10/12). Nas duas vezes o `gfxr-desligar` desfez tudo. O diagnóstico (`~/dqxi-sgsr2/gfxr/<data>/`, no Termux)
ainda não foi recebido.

Com um notebook ligado ao celular por cabo, é possível:
- ver o log do Android ao vivo enquanto o jogo abre, o que mostra em que ponto e por que ele para;
- usar ferramentas que precisam de PC, como o RenderDoc.

## O que o dono faz (uma vez)

1. **No celular:** em *Opções do desenvolvedor*, ligue **Depuração USB**. É uma chave diferente da depuração sem fio.
2. Ligue o cabo USB entre o celular e o notebook.
   - O celular pergunta *Permitir depuração USB?*. Marque *Sempre permitir deste computador* e toque em *Permitir*.
3. **No notebook:** instale o app Claude (https://claude.ai/download) e entre com a mesma conta.
4. No app, abra *Configurações → Claude Code → Remote Control* e escolha uma pasta vazia, criada só para isso.
   - Exemplo: `Documentos/dqxi-usb`.
   - Não escolha a pasta pessoal inteira.
5. Avise na conversa. A sessão pede acesso a essa pasta, e você aprova no app.

O `adb` (Android platform-tools, https://developer.android.com/tools/releases/platform-tools) pode ficar dentro dessa pasta, sem
instalar nada no sistema. A sessão só baixa com a sua aprovação.

Se a pasta não aparecer para a sessão, ou aparecer como indisponível: abra o Claude Code no próprio notebook, nessa pasta, e
comece por este arquivo.

## Regras para quem operar pelo notebook

- Nada é instalado no celular sem a confirmação digitada do dono.
- Nenhuma configuração muda sem cópia verificável e restauração; o kit (`sgsr2/device/dqxi_sgsr2.sh`) já faz isso.
- Saves, RomFS, chaves, traduções e o APK original não são tocados. Ninguém desinstala nada.
- Capturas (`.gfxr`, `.rdc`), imagens do jogo e o logcat inteiro ficam no notebook ou no celular, nunca em repositório público.
- O número de série do aparelho e os endereços da rede local não vão para nenhum repositório.

## Primeiro passo pelo notebook

1. `adb devices -l`, depois `bash sgsr2/device/dqxi_sgsr2.sh identidade`.
   - O kit roda num PC com bash; no Windows, pelo Git Bash.
2. Limpar o logcat, ligar a camada com `gfxr-ligar` e abrir o jogo com `adb logcat -v threadtime` gravando.
3. Desligar com `gfxr-desligar`.
4. Ler o motivo nas linhas do jogo: sinal do sistema, erro da camada, extensão Vulkan ausente ou falha do motor.
5. Conforme o motivo, ajustar a camada ou tentar o RenderDoc. O RenderDoc acompanha a memória mapeada comparando o conteúdo a
   cada envio, sem tratador de SIGSEGV.
