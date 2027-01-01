# Retro em movimento

**Transforme a Linha do Tempo do Google Maps em um vídeo do seu ano.** Mapa animado, quilômetros rodados, voos, países e cidades, no formato vertical dos stories.

Criado por [João Vitor Martins](https://mrtinsjoao.com) · [English version](README.md)

<p align="center">
  <img src="docs/demo.pt-BR.gif" width="270" alt="Trecho do vídeo: a rota é desenhada no mapa enquanto o contador de quilômetros sobe">
  &nbsp;&nbsp;
  <img src="docs/final.pt-BR.png" width="270" alt="Quadro final com o mapa do ano inteiro, voos, países e voltas na Terra">
</p>

<p align="center"><em>A pessoa do exemplo não existe: as viagens são inventadas.</em></p>

- **Tudo roda no seu computador.** O programa não envia sua localização para lugar nenhum.
- **Não precisa programar.** Abra a pasta no Claude Code, no Antigravity ou em outro agente e peça o vídeo.
- **Sai pronto para postar:** um `.mp4` de até 60 segundos e uma imagem `.png` com o resumo.

## Passo 1: exporte sua Linha do Tempo

A exportação é feita **pelo celular**. O Google guarda a Linha do Tempo no próprio aparelho, e ela [não fica disponível no Maps do computador](https://support.google.com/maps/answer/6258979?hl=pt-BR).

**No Android**
1. Abra as **Configurações** do celular (não as do Maps).
2. Toque em **Local** → **Serviços de localização** → **Linha do Tempo**.
3. Toque em **Exportar dados da Linha do Tempo** → **Continuar**.
4. Escolha onde guardar e toque em **Salvar**.

**No iPhone**
1. Abra o **Google Maps** e toque na sua foto de perfil.
2. Toque em **Configurações** → **Conteúdo pessoal**. Em algumas versões, a opção está em **Localização e privacidade**.
3. Toque em **Exportar dados da Linha do Tempo**.
4. Toque em **Salvar em Arquivos**, escolha a pasta e confirme.

Os nomes dos menus mudam de vez em quando. Se não encontrar, veja a [ajuda oficial do Google](https://support.google.com/maps/answer/6258979?hl=pt-BR).

**Leve o arquivo para o computador** por cabo, AirDrop ou pelo seu próprio Google Drive ou iCloud. Ele é um `.json` e mostra onde você mora e por onde andou: **não mande em grupos nem publique**.

<details>
<summary>Minha Linha do Tempo está vazia</summary>

Ela vem desligada de fábrica e só registra depois que você ativa. Se você trocou de celular e fazia backup, dá para recuperar: no Google Maps, abra **Sua linha do tempo** e toque no ícone de nuvem. Sem registro e sem backup, não há como reconstruir o passado, mas você pode ativar agora e fazer o vídeo no ano que vem.
</details>

## Passo 2: gere o vídeo

### Com o Claude Code, o Antigravity ou outro agente (recomendado)

1. Baixe este repositório: botão verde **Code** → **Download ZIP**, e descompacte. Se usa git, clone.
2. Coloque o seu `.json` dentro da pasta **`data`**.
3. Abra a pasta no agente e peça:

> Gere a minha retrospectiva de 2026 com o arquivo que está em data/. Siga o AGENTS.md.

No Claude Code, também funciona digitar `/retro`. O agente instala o que falta, mostra um resumo para você conferir, pergunta se quer mudar algo e gera o vídeo.

### Pelo terminal

Precisa do [Python](https://www.python.org/downloads/) 3.10 ou mais novo.

```bash
# Mac e Linux
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m retro --year 2026 --lang pt
```

```powershell
# Windows
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m retro --year 2026 --lang pt
```

O vídeo e a imagem aparecem na pasta `output`. Quer ver como fica antes de exportar seus dados? Use `--demo --lang pt`.

## Passo 3: deixe do seu jeito

Peça ao agente com suas palavras ("usa o tema claro", "tira o nome da cidade X") ou use as opções:

| Opção | O que faz | Exemplo |
|---|---|---|
| `--year` | Escolhe o ano. Sem isso, usa o mais recente do arquivo | `--year 2024` |
| `--from` e `--to` | Um período qualquer, como uma viagem | `--from 2026-07-01 --to 2026-07-20` |
| `--layout` | `panel` (padrão), com o mapa em um quadro, ou `full`, com o mapa na tela toda | `--layout full` |
| `--theme` | Cores: `classic`, `night`, `paper` ou `aurora` | `--theme paper` |
| `--lang` | Idioma do vídeo: `en` (padrão), `pt` ou `es` | `--lang pt` |
| `--title` | Texto do topo | `--title "volta ao mundo"` |
| `--duration` | Duração máxima em segundos | `--duration 30` |
| `--hide` | Não escreve o nome de um lugar | `--hide "Olinda"` |
| `--rename` | Troca o nome de um lugar | `--rename "Vila Nova de Gaia=Porto"` |
| `--place` | Acrescenta um lugar ao mapa | `--place "Jericoacoara=-2.80,-40.51"` |
| `--drop-country` | Tira um país da conta | `--drop-country "Panamá"` |
| `--summary` | Só mostra os números, sem gerar vídeo | |
| `--preview` | Gera só um quadro, no segundo escolhido | `--preview 20` |

<p align="center"><img src="docs/themes.png" width="720" alt="Layout panel nos temas classic, paper e aurora, e layout full no tema night"></p>

O vídeo sai sem som, para você escolher a música no Instagram, TikTok ou LinkedIn.

## Privacidade

- **Sua casa não aparece.** Casa, trabalho e todo lugar com estadia longa são desenhados no centro da cidade, não no endereço. O mapa nunca aproxima a ponto de mostrar ruas.
- **Seu arquivo não vai para o GitHub por engano.** O `.gitignore` bloqueia a pasta `data` e qualquer `.json`.
- **Atenção ao usar um agente de IA:** o que o agente lê vai para a empresa dele. Este projeto orienta o agente a nunca abrir o seu arquivo e a ler só o resumo, que tem cidades, países, datas do período e totais. Se nem isso você quer compartilhar, use o terminal.
- **O vídeo conta onde você esteve e quando.** Confira antes de postar e use `--hide` no que preferir guardar. O `--hide` tira o nome, mas a rota continua no mapa.

## De onde vêm os números

As distâncias são aproximadas.

- **Estrada:** soma dos pontos de GPS. O Google às vezes registra só um pedaço das viagens longas de carro, então o total pode ser maior que o dele.
- **Voos:** linha direta entre os aeroportos. Voos que o Google não reconheceu são deduzidos pela distância e pela velocidade.
- **Países:** entram os que tiveram pelo menos 2 horas fora de uma conexão. Os demais aparecem no resumo como passagem rápida.
- **Cidades:** a cidade conhecida mais próxima. Lugares pequenos podem ficar sem nome; use `--place`.

## Problemas comuns

| Mensagem ou sintoma | O que fazer |
|---|---|
| "Este é um arquivo antigo do Google Takeout" | Exporte de novo pelo celular, como no passo 1 |
| "…a exportação pode estar incompleta" | Exporte de novo e espere o aviso de conclusão antes de copiar |
| O computador trava ou falta memória | Use `--workers 2` |
| "Falta uma biblioteca do sistema" (servidor Linux ou WSL) | Rode `sudo apt install libegl1 libgl1` |
| A instalação falha em um Mac com chip Intel | A biblioteca gráfica não tem versão recente para esses Macs; use outro computador |

## Contribuir

Ideias, correções e temas novos são bem-vindos. Um tema é um bloco de cores em [`retro/themes.py`](retro/themes.py). Para rodar os testes: `pip install pytest` e `python -m pytest`. **Nunca anexe sua Linha do Tempo em uma issue**; reproduza com `--demo`.

## Licença e créditos

Criado por [João Vitor Martins](https://mrtinsjoao.com) ([@mrtinsjoao](https://github.com/mrtinsjoao)). Se reutilizar o código, mantenha o aviso de autoria da licença.

Código sob licença [MIT](LICENSE): use, mude e compartilhe. Mapa: [Natural Earth](https://www.naturalearthdata.com/) (domínio público). Fontes: [Inter](https://github.com/rsms/inter) e [Barlow](https://github.com/jpt/barlow) (SIL OFL). Ícones: [Material Icons](https://github.com/google/material-design-icons) (Apache 2.0).

Projeto independente, sem vínculo com o Google.
