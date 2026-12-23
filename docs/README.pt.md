<p align="center"><img src="logo.png" width="128" alt=""></p>
<h1 align="center">CS2 Chat Translator</h1>
<p align="center"><a href="../README.md">English</a> · <a href="README.de.md">Deutsch</a> · <a href="README.pl.md">Polski</a> · <b>Português</b> · <a href="README.ru.md">Русский</a> · <a href="README.tr.md">Türkçe</a></p>
<p align="center">Entenda seu time e seus adversários. Traduz o chat do Counter-Strike 2 em tempo real, em um overlay por cima do jogo.<br>
Roda inteiramente no seu PC: sem Google, sem serviço de IA, sem conta.</p>
<p align="center"><a href="https://github.com/tibrusjer/cs2-chat-translator/releases/latest"><b>Baixar para Windows</b></a></p>

![Mensagens do chat em russo, turco e polonês, e ao lado as traduções no overlay](demo.gif)

![A página Chat](chat.png)

## Recursos

- **Tradução em tempo real** do chat do jogo, para qualquer um de 202 idiomas.
- **Fala o seu idioma.** O app está em inglês, alemão, polonês, português do Brasil, russo e turco.
- **Funciona offline.** O modelo de tradução roda no seu processador. Seu chat não é enviado a nenhum serviço de tradução.
- **Conhece as gírias dos jogadores** em 17 idiomas, incluindo russo escrito em letras latinas, além de posições, armas e frases como "2 no B, um com pouca vida".
  Em inglês, alemão, polonês, português, russo e turco, sai do jeito que os jogadores falam.
- **Responda no idioma deles.** Escreva no seu, e a tradução é copiada, pronta para colar no chat. Suas frases mais usadas ficam a uma tecla de distância.
- **Silencie jogadores**, na sua tela e na sua transmissão, com um atalho.
- **Plugin para OBS.** Mostra o chat traduzido aos seus espectadores, mesmo quando você captura só a janela do jogo.
- **Coloque onde quiser**, em qualquer uma das suas telas.
- **Releia o chat** e corrija traduções erradas. O app se lembra das suas.
- **Deixe do seu jeito.** Fonte, tamanho, cores, fundo e layout, com visualização ao vivo. Sua transmissão pode ter outra aparência.
- **Atalhos que você pode mudar**, e que funcionam durante o jogo.
- **Abre junto com o CS2**, se você quiser, e fecha com ele.
- **Encontra o jogo sozinho** pela Steam, ou deixa você escolher a pasta.
- **Reúne frases desconhecidas** em uma lista no seu PC. Um clique abre o GitHub com a lista preenchida, para você ajudar a melhorar o app.

## Download

Você precisa do Windows 10 (versão 1809) ou 11 de 64 bits e de cerca de 1,2 GB de espaço em disco.

| | Instalador | Versão portátil |
|---|---|---|
| Arquivo | `CS2-Chat-Translator-Setup-….exe` | `CS2-Chat-Translator-Portable-….zip` |
| Instalação | Execute. Não precisa de direitos de administrador | Extraia onde quiser e abra `CS2 Chat Translator.exe` |
| Modelo de tradução | Baixado uma vez durante a instalação (800 MB) | Baixado uma vez com um botão no app (800 MB) |
| As configurações ficam em | `%LOCALAPPDATA%\CS2ChatTranslator` | Pasta `data` ao lado do programa, junto com o modelo |
| Novas versões | Instaladas de dentro do app | Instaladas de dentro do app (a partir da 1.4) |

Baixe qualquer uma na [página de versões](https://github.com/tibrusjer/cs2-chat-translator/releases/latest).

> O Windows pode avisar sobre um editor desconhecido, porque o programa não é assinado. Se você baixou da página acima, escolha **Mais informações** e depois **Executar assim mesmo**.

## Primeiros passos

1. **Ative o log do chat.** Na Steam, clique com o botão direito em Counter-Strike 2, escolha **Propriedades** e digite `-condebug` nas **Opções de inicialização**. Assim o jogo grava o console, incluindo o chat, em um arquivo de texto que o app lê.
2. **Use tela cheia em janela** nas configurações de vídeo do CS2. Nada pode ser mostrado por cima da tela cheia exclusiva.
3. **Abra o CS2 Chat Translator.** Na primeira vez, ele guia você por estes passos e pergunta seu idioma. A versão portátil também pede para baixar o modelo de tradução.
4. Clique em **Mostrar teste** para ver como fica, e jogue. Você encontra os passos de novo em **Configurações > Sobre**.

Ao fechar a janela, o app continua rodando ao lado do relógio. Para sair, clique no ícone com o botão direito. Isso também encerra o pequeno auxiliar que espera pelo CS2, até você abrir o app ou reiniciar o Windows. Passe o mouse sobre um ⓘ para ler mais sobre uma configuração.

## Como usar

### Atalhos

| Padrão | O que faz |
|---|---|
| Ctrl + Alt + F7 | Silencia quem escreveu a última mensagem na tela |
| Ctrl + Alt + F8 | Escreve uma resposta |
| Ctrl + Alt + F9 | Mostra ou oculta o overlay |
| Ctrl + Alt + F10 | Move o overlay |

Para mudar um deles, abra **Configurações > Atalhos**, clique nele e pressione as novas teclas. Backspace desativa, Esc cancela.

### Mover o overlay

Pressione Ctrl + Alt + F10 ou clique em **Mover** na página **Overlay**. Arraste a caixa com mensagens de exemplo para qualquer lugar de qualquer tela e clique em **Pronto**.
Durante uma partida, abra antes o menu do CS2 com Esc, para ter o ponteiro do mouse.

### Mudar a aparência

A página **Overlay** mostra cada mudança na hora. Cores, layout e o que mostrar ficam em **Mais opções**.

![A página Overlay com a visualização ao vivo](overlay.png)

### O idioma do app

O app abre no idioma do Windows, se o tiver, e em inglês caso contrário. Mude em **Configurações > Idioma do app**.

Os textos estão em [`cs2trans/ui`](../cs2trans/ui), um arquivo por idioma, com o texto em inglês à esquerda. Não foram escritos por falantes nativos, então correções são muito bem-vindas:
abra uma issue ou um pull request. Deixe como estão as palavras entre chaves, como `{keys}`.

### Corrigir uma tradução

A página **Chat** mostra as últimas 200 mensagens desde que você abriu o app. Se uma tradução estiver errada, clique em **Editar** ao lado dela e digite uma melhor. O app passa a usar a sua.
**Minhas traduções** lista todas e permite removê-las. O chat em si não é salvo: some quando você fecha o app.

Se você não sabe o que uma mensagem quer dizer, clique em **Em dúvida**. Ela vai para o topo da lista de frases a traduzir depois, em **Configurações > Melhorar as traduções**. Clique de novo para desfazer.

### Responder

Pressione Ctrl + Alt + F8, escreva no seu idioma e pressione Enter. A tradução é copiada. Abra o chat do jogo, pressione Ctrl + V e Enter.
É usado o idioma da última mensagem estrangeira; pressione Tab para escolher outro. O app nunca digita nem envia nada no jogo por você.

Para frases que você usa muito, abra a janela de resposta e pressione de **F1** a **F8**: a frase é traduzida e copiada na hora. Escreva as suas em **Configurações > Respostas rápidas**.

### Silenciar

Todos que escreveram aparecem na página **Chat**, em **Jogadores**. Desligue um jogador para ocultar o que ele escreve.

### Transmitir com o OBS

1. Feche o OBS, abra a página **Transmissão** e clique em **Adicionar ao OBS**. Você precisa do OBS 28 ou mais recente.
2. Abra o OBS. Cada cena com captura de jogo ou de janela recebe uma camada chamada **CS2 Chat Translation**.
3. Mova, redimensione, oculte ou exclua a camada como qualquer outra fonte. Para adicionar você mesmo: **Tools > Add CS2 chat translation to this scene**.

Desligue **Mesma aparência do jogo** para dar à transmissão um estilo próprio, por exemplo com contorno e sem fundo.
Deixe o app aberto enquanto transmite. Se você captura a tela inteira, o overlay normal já aparece e o plugin não é necessário.

### Atualizar

O app avisa quando há uma nova versão. Para verificar você mesmo, abra **Configurações** e clique em **Buscar atualizações**.

## Bom saber

- **Idiomas:** o app reconhece alfabetos não latinos e 27 idiomas em letras latinas. Em mensagens muito curtas, ele considera os idiomas que o jogador já escreveu antes. Se ainda houver dúvida, a mensagem fica como está.
- **Qualidade:** é um modelo pequeno, feito para rodar no seu PC. Os idiomas grandes ficam bons, os pequenos podem ficar toscos. As gírias funcionam melhor em inglês, alemão, polonês, português, russo e turco.
- **É seguro usar?** O app lê um arquivo de texto que o jogo grava e desenha uma janela comum. Ele não lê a memória do jogo, não altera arquivos do jogo nem coloca nada dentro dele.
  Não é feito nem aprovado pela Valve, então ninguém pode prometer como ela o vê.
- **Internet:** usada para baixar uma vez o modelo e o detector de idiomas, e para procurar uma nova versão uma vez por dia. Esta última pode ser desligada em **Configurações > Avançado**. Se você permitir, o app também envia frases que não entendeu; veja abaixo.

## Quando algo não funciona

| Problema | Tente |
|---|---|
| "Ative o log do chat no CS2" | Adicione `-condebug` às opções de inicialização e abra o CS2 uma vez |
| Nenhuma mensagem no jogo | A página **Chat** mostra todas as mensagens e por que não estão na tela. Por padrão, só aparecem mensagens em outros idiomas; mude isso na página **Overlay**. Use também tela cheia em janela |
| A mensagem de teste funciona, mas o chat não | Confira a pasta do jogo em **Configurações > Avançado** |
| Um atalho diz "Usado por outro programa" | Clique nele e pressione outras teclas |
| A camada no OBS está vazia | Abra este app e espere uma mensagem no chat |
| Algumas mensagens não são traduzidas | Clique em **Editar** ao lado delas na página **Chat** e adicione uma tradução |
| Outra coisa | Clique em **Relatar** em **Configurações > Sobre**. Abre um formulário no GitHub já com a versão do app e os erros recentes, sem mensagens do chat nem nomes |

## Melhorar as traduções

As listas de gírias são arquivos de texto simples em [`cs2trans/slang`](../cs2trans/slang), um por idioma, e [`cs2trans/slang/said`](../cs2trans/slang/said) tem o jeito como os jogadores falam em outros idiomas além do inglês. Correções de falantes nativos são muito bem-vindas: abra uma issue ou um pull request.

O app pode enviar sozinho, depois de uma partida, as frases que não entendeu, para entrarem em uma atualização. Ele pergunta antes e só faz isso se você aceitar: **Configurações > Melhorar as traduções > Enviar automaticamente após cada partida**.
São enviados a mensagem, os idiomas, a tradução do próprio app e a versão. Nenhum nome de jogador e nada sobre você; mensagens que pareçam conter links, endereços ou números longos ficam de fora.

Você também pode enviá-las por conta própria: **Configurações > Melhorar as traduções > Enviar**. Isso abre uma issue preenchida aqui no GitHub. Você precisa de uma
conta gratuita, e o que você envia é público, então revise antes. Nada é enviado até você confirmar.
Como as listas funcionam, e como rodar ou compilar o app você mesmo, está em [DEVELOPING.md](DEVELOPING.md) (em inglês).

## Créditos e licenças

- O código deste app: [MIT](../LICENSE). Você pode usar, alterar e compartilhar, inclusive nos seus próprios projetos. O modelo de tradução tem uma licença própria, mais restrita:
- Modelo de tradução: [NLLB-200](https://github.com/facebookresearch/fairseq/tree/nllb), da Meta AI, [convertido](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8) por JustFrederik.
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **apenas para uso não comercial**.
- Feito com [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece) e [Lingua](https://github.com/pemistahl/lingua-py).
- Não é feito pela Valve nem ligado a ela. Counter-Strike é uma marca registrada da Valve Corporation. O logotipo é original e não usa nenhuma arte da Valve.
- [Política de privacidade](PRIVACY.md) · [Política de assinatura de código](CODE_SIGNING.md) (em inglês)
