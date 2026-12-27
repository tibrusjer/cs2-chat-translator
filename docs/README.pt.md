<p align="center"><img src="logo.png" width="128" alt=""></p>
<h1 align="center">CS2 Chat Translator</h1>
<p align="center"><a href="../README.md">English</a> · <a href="README.de.md">Deutsch</a> · <a href="README.pl.md">Polski</a> · <b>Português</b> · <a href="README.ru.md">Русский</a> · <a href="README.tr.md">Türkçe</a></p>
<p align="center">Entenda seu time e seus adversários. Traduz o chat do Counter-Strike 2 em tempo real, em um overlay por cima do jogo.<br>
Roda inteiramente no seu PC: sem Google, sem serviço de IA, sem conta.</p>
<p align="center"><a href="https://github.com/tibrusjer/cs2-chat-translator/releases/latest"><b>Baixar para Windows</b></a></p>

![Mensagens do chat em russo, turco e polonês, e ao lado as traduções no overlay](demo.gif)

![A página Texto](chat.png)

## Recursos

- **Tradução em tempo real** do chat do jogo, para qualquer um de 202 idiomas.
- **Fala o seu idioma.** O app está em inglês, alemão, polonês, português do Brasil, russo e turco.
- **Funciona offline.** O modelo de tradução roda no seu processador. Seu chat não é enviado a nenhum serviço de tradução.
- **Conhece as gírias dos jogadores** em 58 idiomas, incluindo russo escrito em letras latinas, além de posições, armas e frases como "2 no B, um com pouca vida".
- **Entende dialetos e expressões.** "Ka gjør du" (norueguês), "ich ha kei Gäld" (alemão suíço) ou "вешаешь лапшу" (em russo, "você está mentindo") são traduzidos pelo sentido, não palavra por palavra. As listas têm as palavras comuns, não todas as locais.
  Em inglês, alemão, polonês, português, russo e turco, sai do jeito que os jogadores falam.
- **Responda no idioma deles.** Escreva no seu, e a tradução é copiada, pronta para colar no chat. Suas frases mais usadas ficam a uma tecla de distância.
- **Silencie jogadores**, na sua tela e na sua transmissão, com um atalho.
- **Chat de voz também (teste).** O que os companheiros dizem vira texto traduzido, no seu próprio PC. Você escolhe o modelo de fala, e o app também pode ouvir o Discord.
- **Plugin para OBS.** Mostra o chat traduzido aos seus espectadores, mesmo quando você captura só a janela do jogo. Texto e voz podem ser desligados separadamente ou ter cada um a sua camada.
- **Coloque onde quiser**, em qualquer uma das suas telas.
- **Uma janela de chat para a sua segunda tela**, se você não quiser nada por cima do jogo.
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
| Instalação | Execute e escolha uma pasta. Não precisa de direitos de administrador | Extraia onde quiser e abra `CS2 Chat Translator.exe` |
| Modelo de tradução | Baixado uma vez durante a instalação (800 MB) | Baixado uma vez com um botão no app (800 MB) |
| As configurações ficam em | `%LOCALAPPDATA%\CS2ChatTranslator` | Pasta `data` ao lado do programa, junto com o modelo |
| Novas versões | Instaladas de dentro do app | Instaladas de dentro do app (a partir da 1.4) |

Baixe qualquer uma na [página de versões](https://github.com/tibrusjer/cs2-chat-translator/releases/latest).

> O Windows pode avisar sobre um editor desconhecido, porque o programa não é assinado. Se você baixou da página acima, escolha **Mais informações** e depois **Executar assim mesmo**.

## Primeiros passos

1. **Abra o CS2 Chat Translator.** Na primeira vez, uma única página configura tudo: seu idioma, seu nome (obtido da Steam), o log do chat, o modelo de tradução e o lugar do overlay.
2. **Ative o log do chat.** Clique em **Copiar e abrir a Steam** nessa página e cole `-condebug` nas **Opções de inicialização**. Ou faça você mesmo: na Steam, clique com o botão direito em Counter-Strike 2 e escolha **Propriedades**. Assim o jogo grava o console, incluindo o chat, em um arquivo de texto que o app lê.
3. **Use tela cheia em janela** nas configurações de vídeo do CS2. Nada pode ser mostrado por cima da tela cheia exclusiva.
4. Clique em **Mostrar teste** para ver como fica, e jogue. Você encontra os passos de novo em **Configurações > Sobre**.

Ative **Configurações > Continuar rodando ao fechar a janela** se quiser que, ao fechar a janela, o app continue rodando ao lado do relógio. Para sair, clique no ícone com o botão direito. Isso também encerra o pequeno auxiliar que espera pelo CS2, até você abrir o app ou reiniciar o Windows. Passe o mouse sobre um ⓘ para ler mais sobre uma configuração.
Procurando algo? Digite no campo de busca no topo do menu ou pressione Ctrl + F: ele encontra qualquer opção e leva você até ela.
O botão no topo do menu liga ou desliga o app inteiro, e a cor mostra o que ele está fazendo: verde traduz, azul só coleta dados, laranja ainda não está pronto e vermelho está desligado.
Clique com o botão direito no ícone ao lado do relógio para ligar e desligar rapidamente o overlay, o chat de voz e **Apenas coletar dados**. Suas próprias mensagens aparecem como as de todos. Para deixá-las de fora, desligue **Configurações > Chat > Mostrar minhas próprias mensagens**.

## Como usar

### Atalhos

| Padrão | O que faz |
|---|---|
| Ctrl + Alt + F7 | Silencia quem escreveu a última mensagem na tela |
| Ctrl + Alt + F8 | Escreve uma resposta |
| Ctrl + Alt + F9 | Mostra ou oculta o overlay |
| Ctrl + Alt + F10 | Move o overlay |
| Ctrl + Alt + F11 | Ocultar o chat da transmissão |

Para mudar um deles, abra **Configurações > Atalhos**, clique nele e pressione as novas teclas. Backspace desativa, Esc cancela.

### Mover o overlay

Pressione Ctrl + Alt + F10 ou clique em **Mover** na página **Overlay**. Arraste a caixa com mensagens de exemplo para qualquer lugar de qualquer tela e clique em **Pronto**.
Durante uma partida, abra antes o menu do CS2 com Esc, para ter o ponteiro do mouse.

### Mudar a aparência

A página **Overlay** mostra cada mudança na hora. As configurações ficam em quatro páginas curtas: **Posição**, **Aparência**, **Mensagens** e **Cores**.

![A página Overlay com a visualização ao vivo](overlay.png)

### Chat em uma segunda tela

1. Abra **Configurações > Chat** e ligue **Chat em uma janela própria**.
2. Arraste a janela para a outra tela e deixe-a do tamanho que quiser. Da próxima vez ela abre no mesmo lugar.
3. Se não quiser mais o overlay, pressione Ctrl + Alt + F9.

A janela mostra todo o chat e o que foi dito, com o mais novo em cima. As letras têm o tamanho das do overlay: mude na página **Overlay**, em **Aparência**.

### O idioma do app

O app abre no idioma do Windows, se o tiver, e em inglês caso contrário. Mude em **Configurações > Idioma do app**.

Os textos estão em [`cs2trans/ui`](../cs2trans/ui), um arquivo por idioma, com o texto em inglês à esquerda. Não foram escritos por falantes nativos, então correções são muito bem-vindas:
abra uma issue ou um pull request. Deixe como estão as palavras entre chaves, como `{keys}`.

### Corrigir uma tradução

A página **Texto** mostra as últimas 200 mensagens desde que você abriu o app. Se uma tradução estiver errada, clique em **Errado?** ao lado dela e digite uma melhor. O app passa a usar a sua.
**Minhas traduções** lista todas e permite removê-las. O chat em si não é salvo: some quando você fecha o app.

Se você não sabe o que uma mensagem quer dizer, clique em **Em dúvida**. Ela vai para o topo da lista de frases a traduzir depois, em **Configurações > Melhorar as traduções**. Clique de novo para desfazer.

Se o app confundiu o idioma de uma mensagem curta:

1. Abra **Configurações > Chat** e ligue **Repetir com outro idioma**.
2. Na página **Texto**, clique em **Repetir** ao lado da mensagem e escolha o idioma certo. Ela é traduzida de novo.

O app se lembra do idioma dessa mensagem até você fechá-lo.

### Responder

Pressione Ctrl + Alt + F8, escreva no seu idioma e pressione Enter. A tradução é copiada. Abra o chat do jogo, pressione Ctrl + V e Enter.
É usado o idioma da última mensagem estrangeira; pressione Tab para escolher outro. O app nunca digita nem envia nada no jogo por você.

Para frases que você usa muito, abra a janela de resposta e pressione de **F1** a **F8**: a frase é traduzida e copiada na hora. Escreva as suas em **Configurações > Respostas rápidas**.

### Silenciar

Todos que escreveram aparecem na página **Texto**, em **Jogadores**. Desligue um jogador para ocultar o que ele escreve.

### Ocultar ofensas e insultos

Coloca *** no lugar das palavras: na tradução, no texto original e nos nomes dos jogadores. Fica desligado até você ligar, separadamente para você e para os espectadores:

- **No jogo:** abra **Overlay**, depois **Mensagens**, e escolha **Discurso de ódio** ou **Ódio, insultos, palavrões** ao lado de **Ocultar ofensas e insultos**.
- **Na transmissão:** a mesma escolha está na página **Transmissão**.

O filtro conhece as palavras comuns em muitos idiomas, também escritas com números ou asteriscos, mas nenhum filtro pega tudo. As páginas **Texto** e **Voz** continuam mostrando tudo.

Para silenciar quem não para, escolha uma quantidade ao lado de **Silenciar automaticamente**, em **Overlay** e **Mensagens**. Vale para uma partida, e você pode desfazer em **Jogadores** na página **Texto**.

### Chat de voz (teste)

O app também pode mostrar o que os companheiros dizem em outros idiomas. Fica desligado até você ligar:

1. Abra a página **Voz** e escolha um modelo de fala. O **Parakeet** é o melhor para a maioria; o **GigaAM**, se você encontra principalmente russos.
2. Clique em **Baixar** e espere aparecer **Em uso**.
3. Ligue **Traduzir o chat de voz**.
4. Jogue. O que foi dito em outro idioma aparece no overlay com [VOICE] na frente, e na página **Voz**.

O jogo pode ficar mais lento: o processador trabalha enquanto alguém fala, e são usados de 400 MB a 2 GB de memória, dependendo do modelo. Se notar isso, desligue de novo.
O app não fica maior por isso: nada é baixado antes de você pedir. Ele ouve apenas o som do CS2, e o Discord se você quiser, no seu PC, e não grava nada. Ele não sabe quem está falando.

| Modelo | Download | Palavras erradas de 100 | Atraso | Memória | Bom saber |
|---|---|---|---|---|---|
| Parakeet v3 | 694 MB | 10 | 0,3 s | 1000 MB | O melhor para a maioria. 25 idiomas europeus, sem turco |
| Parakeet Ultra | 692 MB | 11 | 0,6 s | 1050 MB | Melhor em russo, mais fraco em polonês e alemão |
| GigaAM | 269 MB | 6 (russo) | 0,2 s | 400 MB | O melhor para russo. Só russo e inglês |
| Whisper tiny | 126 MB | mais de 70 | 0,5 s | 400 MB | A maioria das frases sai errada |
| Whisper base | 183 MB | 40 | 0,8 s | 650 MB | 99 idiomas. Fraco em polonês e turco |
| Whisper small | 397 MB | 24 | 3 s | 1300 MB | 99 idiomas. Atrasado, e pesa no processador |
| Whisper turbo | 1059 MB | 9 | 4 s | 2000 MB | O mais preciso e o melhor para turco. Atrasado, e o que mais pesa no processador |
| Omnilingual | 314 MB | 34 | 0,8 s | 700 MB | 1600 idiomas. Uma em cada três palavras sai errada |
| Vosk | 68 a 180 MB | 23 a 46 | 0,3 s | 650 MB | 23 idiomas, um de cada vez. Leve para o processador |

Medido com frases lidas e o som do jogo ao fundo. O chat de voz real é mais difícil.
Modelos com várias versões têm uma lista. Com **Seu próprio modelo** você usa um que já tem: escolha a pasta com os arquivos descompactados de um modelo para sherpa-onnx ou Vosk.
O chat de voz pode ter uma caixa própria no overlay, com lugar e aparência próprios: abra a página do overlay e ligue **Chat de voz em uma caixa própria**.

**Deixar idiomas de fora:** na página **Voz**, clique em **Escolher idiomas** ao lado de **Idiomas a deixar de fora** e marque quantos quiser, por exemplo o seu. O que é dito neles não é traduzido nem mostrado em lugar nenhum. O chat de texto continua igual.

**Ouviu errado?** Na página **Voz**, clique em **Entendeu errado** ao lado da linha e escreva o que foi dito de verdade. A linha é traduzida de novo, e o app corrige as mesmas palavras a partir de agora. Isso fica no seu PC.

**Discord:** ligue **Ouvir também o Discord** na página **Voz** para traduzir também uma chamada do Discord, enquanto o CS2 está aberto. O app ouve tudo o que o Discord toca, inclusive uma transmissão que você assiste lá, mas não você. O processador trabalha mais quando falam nos dois.
O app encontra o Discord e o Vesktop sozinho. Se você usa outro, abra-o e escolha-o ao lado do botão.

### Transmitir com o OBS

1. Feche o OBS, abra a página **Transmissão** e clique em **Adicionar ao OBS**. Você precisa do OBS 28 ou mais recente.
2. Abra o OBS. Cada cena com captura de jogo ou de janela recebe uma camada chamada **CS2 Chat Translation**.
3. Mova, redimensione, oculte ou exclua a camada como qualquer outra fonte. Para adicionar você mesmo: **Tools > Add CS2 chat translation to this scene**.

**Escolha o que seus espectadores veem.** Na página **Transmissão**, clique em **Chat de texto** ou **Chat de voz** ao lado de **Mostrar na transmissão** para tirar ou trazer de volta. Funciona também durante a transmissão.

**Algo ruim na tela?** Pressione Ctrl + Alt + F11 ou clique em **Ocultar** ao lado de **Ocultar o chat agora** na página **Transmissão**. Tudo some da transmissão na hora, até você pressionar de novo.

**Separe texto e voz.** Ligue **Chat de voz em uma camada própria**. Em alguns segundos o OBS recebe uma segunda camada, chamada **CS2 Voice Translation**, em cada cena que tem a camada do chat. Mova, redimensione ou oculte cada uma no OBS.
Com **Mesma aparência do jogo** desligado, cada uma tem seu estilo: escolha **Chat de texto** ou **Chat de voz** ao lado de **Configurações de**.

Se você adicionou o plugin com uma versão anterior, feche o OBS, abra este app e depois abra o OBS de novo.

Desligue **Mesma aparência do jogo** para dar à transmissão um estilo próprio, por exemplo com contorno e sem fundo.
Deixe o app aberto enquanto transmite. Se você captura a tela inteira, o overlay normal já aparece e o plugin não é necessário.

### Atualizar

O app avisa quando há uma nova versão. Para verificar você mesmo, abra **Configurações** e clique em **Buscar atualizações**.

## Bom saber

- **Idiomas:** o app reconhece todos os 202 idiomas do modelo de tradução. Os mais comuns são reconhecidos melhor; os raros precisam de algumas palavras. Em mensagens muito curtas, ele considera os idiomas que o jogador já escreveu antes. Se ainda houver dúvida, a mensagem fica como está.
- **Qualidade:** é um modelo pequeno, feito para rodar no seu PC. Os idiomas grandes ficam bons, os pequenos podem ficar toscos. As gírias funcionam melhor em inglês, alemão, polonês, português, russo e turco.
- **É seguro usar?** O app lê um arquivo de texto que o jogo grava e desenha uma janela comum. Ele não lê a memória do jogo, não altera arquivos do jogo nem coloca nada dentro dele.
  Não é feito nem aprovado pela Valve, então ninguém pode prometer como ela o vê.
- **Internet:** usada para baixar uma vez o modelo e o detector de idiomas, e para procurar uma nova versão uma vez por dia. Esta última pode ser desligada em **Configurações > Avançado**. Se você permitir, o app também envia frases que não entendeu; veja abaixo.

## Quando algo não funciona

| Problema | Tente |
|---|---|
| "Ative o log do chat no CS2" | Adicione `-condebug` às opções de inicialização e abra o CS2 uma vez |
| Nenhuma mensagem no jogo | A página **Texto** mostra todas as mensagens e por que não estão na tela. Por padrão, só aparecem mensagens em outros idiomas; mude isso na página **Overlay**. Use também tela cheia em janela |
| A mensagem de teste funciona, mas o chat não | Confira a pasta do jogo em **Configurações > Avançado** |
| Um atalho diz "Usado por outro programa" | Clique nele e pressione outras teclas |
| A camada no OBS está vazia | Abra este app e espere uma mensagem no chat |
| Algumas mensagens não são traduzidas | Clique em **Traduzir** ao lado delas na página **Texto** e adicione uma tradução |
| Outra coisa | Clique em **Relatar** em **Configurações > Sobre**. Abre um formulário no GitHub já com a versão do app e os erros recentes, sem mensagens do chat nem nomes |

## Melhorar as traduções

As listas de gírias são arquivos de texto simples em [`cs2trans/slang`](../cs2trans/slang), um por idioma, e [`cs2trans/slang/said`](../cs2trans/slang/said) tem o jeito como os jogadores falam em outros idiomas além do inglês. Correções de falantes nativos são muito bem-vindas: abra uma issue ou um pull request.

Gírias novas e corrigidas chegam uma vez por dia sem precisar de uma nova versão: o app baixa uma pequena lista desta página no GitHub. Você pode desligar isso em **Configurações > Melhorar as traduções > Baixar gírias novas todo dia**.

O app pode enviar sozinho, depois de uma sessão, as frases que não entendeu, para entrarem em uma atualização. Ele pergunta antes e só faz isso se você aceitar: **Configurações > Melhorar as traduções > Enviar automaticamente após cada sessão**.
São enviados a mensagem, os idiomas, a tradução do próprio app e a versão. Nenhum nome de jogador e nada sobre você; mensagens que pareçam conter links, endereços ou números longos ficam de fora.

Você também pode enviá-las por conta própria: **Configurações > Melhorar as traduções > Enviar**. Isso abre uma issue preenchida aqui no GitHub. Você precisa de uma
conta gratuita, e o que você envia é público, então revise antes. Nada é enviado até você confirmar.
Como as listas funcionam, e como rodar ou compilar o app você mesmo, está em [DEVELOPING.md](DEVELOPING.md) (em inglês).

**Ajude a treinar nosso próprio modelo de tradução (desligado por padrão).** Com **Configurações > Melhorar as traduções > Enviar chat e transcrições de voz para treinar o modelo**, o app coleta o chat do jogo e as transcrições de voz e os envia depois de uma sessão. Eles são usados para treinar um modelo próprio de tradução e localização, e para mais nada.
O app explica isso antes e só começa depois que você concordar. Nenhum nome de jogador, nada do Discord, e mensagens que pareçam conter links, endereços ou números longos ficam de fora. É o que você e outros jogadores escreveram e disseram, e não pode ser retirado depois de enviado.
Com **Configurações > Apenas coletar dados**, no topo da página, o app faz só isso: sem overlay, nada na stream e sem tradução. O chat de voz também é transcrito, se você tiver baixado um modelo de fala.

## Créditos e licenças

- O código deste app: [MIT](../LICENSE). Você pode usar, alterar e compartilhar, inclusive nos seus próprios projetos. O modelo de tradução tem uma licença própria, mais restrita:
- Modelo de tradução: [NLLB-200](https://github.com/facebookresearch/fairseq/tree/nllb), da Meta AI, [convertido](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8) por JustFrederik.
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **apenas para uso não comercial**.
- As tabelas que diferenciam os idiomas e as frases curtas do dia a dia foram feitas a partir de [FLORES-200 and NLLB-Seed](https://github.com/facebookresearch/flores) (Meta AI, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Tatoeba](https://tatoeba.org) ([CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/)), [Wikipedia](https://www.wikipedia.org) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Steam Reviews](https://www.kaggle.com/datasets/kieranpoc/steam-reviews) (kieranpoc, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)).
- Feito com [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6, LGPL 3.0), [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece) e [Lingua](https://github.com/pemistahl/lingua-py).
- Chat de voz, baixado só se você escolher: [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), [Vosk](https://alphacephei.com/vosk/) (Apache 2.0), [Silero VAD](https://github.com/snakers4/silero-vad), [Whisper](https://github.com/openai/whisper) (OpenAI, MIT), [Parakeet](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) (NVIDIA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [Parakeet Ultra](https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8) (Moondream, CC BY 4.0), [GigaAM](https://github.com/salute-developers/GigaAM) (MIT), [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) (Meta, Apache 2.0).
- Não é feito pela Valve nem ligado a ela. Counter-Strike é uma marca registrada da Valve Corporation. O logotipo é original e não usa nenhuma arte da Valve.
- [Política de privacidade](PRIVACY.md) · [Política de assinatura de código](CODE_SIGNING.md) (em inglês)
