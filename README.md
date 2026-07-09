# servo-motor-control-python-arduino

Projeto final da disciplina de **Sistemas Digitais**: uma aplicação desktop
em **Python (PySide6)** para gravar, simular e executar posturas de **6
servomotores**, controlados via **Arduino Uno + protocolo Firmata**.

![screenshot-placeholder](docs/screenshot-aba1.png)
> _Coloque aqui um print da Aba 1 (Gravação) quando disponível._

---

## 1. Objetivo

Permitir que o usuário:

1. **Grave** posturas manualmente, ajustando ângulo e velocidade de cada
   servo por sliders, definindo nome, ordem de execução e modo
   (sequencial/simultâneo);
2. **Salve** essas posturas como um "vetor de controle" textual em `logs/`;
3. **Execute** essas posturas em **modo simulação** (sem hardware) com
   servos virtuais animados na tela;
4. **Execute** as mesmas posturas em um **Arduino Uno real**, via Firmata,
   com movimento suave por interpolação.

## 2. Conceitos de Sistemas Digitais abordados

- **PWM (Pulse Width Modulation)**: controle de posição angular de
  servomotores via largura de pulso.
- **Comunicação serial / protocolo Firmata**: troca de mensagens
  padronizadas entre host (Python) e microcontrolador (Arduino), sem
  necessidade de firmware customizado.
- **Vetores de controle**: representação de um estado multi-atuador (6
  motores) como uma única string estruturada, análoga a um frame de
  controle em barramentos digitais.
- **Automação e sequenciamento**: execução ordenada (sequencial) vs.
  paralela (simultânea) de comandos.
- **Interpolação/rampa de controle**: movimento suave por passos
  intermediários, evitando transições bruscas no atuador.
- **Simulação de hardware**: validação da lógica de controle antes de
  acionar o sistema físico.
- **Persistência de estado**: gravação/leitura de configurações em arquivo
  (memória não volátil).

## 3. Requisitos de hardware

- Arduino Uno (ou compatível).
- 6 servomotores (SG90 ou similares).
- Fonte externa de 5V-6V para alimentar os servos (recomendado).
- Cabo USB para conexão com o computador.

## 4. Requisitos de software

- Python 3.10+
- Arduino IDE (apenas para carregar o firmware StandardFirmata uma única
  vez — veja [`arduino/README.md`](arduino/README.md))
- Dependências Python listadas em `requirements.txt` (PySide6, pyfirmata2,
  pytest)

## 5. Instalação

```bash
# Clone o repositório e entre na pasta
cd servo-motor-control-python-arduino

# (Recomendado) crie um ambiente virtual
python3 -m venv .venv
source .venv/bin/activate      # Linux/Mac
# .venv\Scripts\activate       # Windows

# Instale as dependências
pip install -r requirements.txt
```

## 6. Como carregar o Firmata no Arduino Uno

Veja o guia detalhado em [`arduino/README.md`](arduino/README.md). Resumo:

```
Arduino IDE > Arquivo > Exemplos > Firmata > StandardFirmata > Carregar
```

Isso só precisa ser feito **uma vez** por Arduino.

## 7. Como descobrir a porta serial

### Linux

```bash
ls /dev/tty*
# procure por algo como /dev/ttyACM0 ou /dev/ttyUSB0
# dica: rode o comando com e sem o Arduino conectado e compare a diferença
dmesg | grep tty
```

### Windows

1. Abra o **Gerenciador de Dispositivos**.
2. Expanda **Portas (COM & LPT)**.
3. Procure por "Arduino Uno (COMx)" — `x` é o número da porta (ex.: `COM3`).

## 8. Como executar o projeto

```bash
python src/main.py
```

A aplicação abre com 3 abas. **Não é necessário ter um Arduino conectado**
para usar as Abas 1 e 2 (modo simulação).

## 9. Como usar a Aba 1 — Gravação de Posturas

1. Para cada motor (M1 a M6), ajuste:
   - **Nome** do motor (opcional, só para identificação);
   - **Ângulo** (0° a 180°) via slider — o servo virtual à direita se move
     em tempo real;
   - **Velocidade** (1 = mais lento, 10 = mais rápido).
2. Preencha:
   - **Nome da postura** (ex.: `Ex1`);
   - **Ordem de execução** (ex.: `1-2-3-4-5-6` ou `3-1-2-6-5-4`);
   - **Modo de execução**: Sequencial ou Simultâneo.
3. Clique em **"Gerar vetor de controle"** para pré-visualizar a string
   gerada.
4. Clique em **"Salvar postura"** para gravar em `logs/<nome>.txt` (+
   `logs/<nome>.json` auxiliar).

## 10. Como usar a Aba 2 — Simulação

1. Clique em **"Atualizar lista"** para recarregar as posturas salvas em
   `logs/`.
2. Selecione uma postura na lista (ou navegue com **Anterior/Próximo**) —
   o vetor de controle carregado aparece na área de texto.
3. Clique em **"Executar em simulação"** — os servos virtuais se movem
   suavemente (interpolação), respeitando ângulos, velocidades, ordem e
   modo salvos no vetor.
4. Use **"Parar execução"** para interromper a qualquer momento.

## 11. Como usar a Aba 3 — Arduino Real

1. Conecte o Arduino Uno via USB (com o StandardFirmata já carregado).
2. Informe a **porta serial** (ex.: `/dev/ttyACM0`, `/dev/ttyUSB0` ou
   `COM3`).
3. Clique em **"Conectar"** — o status muda para "● Conectado em ...", e
   todos os servos são inicializados em 0°.
4. Selecione uma postura salva na lista.
5. Clique em **"Executar postura no Arduino"** — os ângulos são enviados
   por interpolação suave, respeitando velocidade individual, ordem e modo.
6. Clique em **"Desconectar"** ao terminar.

Erros comuns (porta inválida, Arduino não conectado, etc.) são exibidos em
caixas de diálogo e no log de eventos da aba.

## 12. Formato do vetor de controle

Cada postura é serializada como uma única string, no formato:

```
<Nome>_M1_<ang1>_V1_<vel1>_M2_<ang2>_V2_<vel2>_M3_<ang3>_V3_<vel3>_
M4_<ang4>_V4_<vel4>_M5_<ang5>_V5_<vel5>_M6_<ang6>_V6_<vel6>_
ORDEM_<n-n-n-n-n-n>_MODO_<SEQUENCIAL|SIMULTANEO>
```

### Exemplo

```
Ex1_M1_30_V1_5_M2_60_V2_8_M3_90_V3_10_M4_45_V4_6_M5_120_V5_7_M6_20_V6_4_ORDEM_1-2-3-4-5-6_MODO_SEQUENCIAL
```

Este exemplo significa: postura "Ex1", M1 vai a 30° com velocidade 5, M2 vai
a 60° com velocidade 8, ..., M6 vai a 20° com velocidade 4, executando na
ordem 1→2→3→4→5→6, em modo sequencial (um motor de cada vez).

As funções responsáveis por essa codificação/decodificação estão em
`src/vector_codec.py`:

- `gerar_vetor(postura) -> str`
- `parse_vetor(texto) -> Posture`

Além do `.txt` (obrigatório), cada postura também gera um `.json` auxiliar
com os mesmos dados em formato estruturado, incluindo os nomes amigáveis
dos motores.

## 13. Mapeamento dos motores

| Motor | Pino Arduino (PWM) |
|-------|---------------------|
| M1    | 3                   |
| M2    | 5                   |
| M3    | 6                   |
| M4    | 9                   |
| M5    | 10                  |
| M6    | 11                  |

Todos os servos iniciam em **0°** ao conectar.

## 14. Possíveis erros e soluções

| Erro | Causa provável | Solução |
|------|------------------|---------|
| "Arduino não conectado" | Tentou executar postura na Aba 3 sem conectar antes | Clique em "Conectar" informando a porta correta |
| "Não foi possível conectar na porta..." | Porta serial errada, cabo desconectado, ou outro programa usando a porta | Feche o Serial Monitor da Arduino IDE; confira a porta em `Gerenciador de Dispositivos` (Windows) ou `ls /dev/tty*` (Linux) |
| "Postura não encontrada" | Nome de postura não existe em `logs/` | Clique em "Atualizar lista" ou verifique se o `.txt` existe |
| "Vetor mal formatado" | Arquivo `.txt` editado manualmente de forma incorreta | Recrie a postura pela Aba 1 |
| "Ângulo fora do intervalo permitido" | Ângulo fora de 0-180 | Ajuste o slider dentro do intervalo válido |
| "Velocidade fora do intervalo permitido" | Velocidade fora de 1-10 | Ajuste o campo de velocidade |
| "Ordem mal formatada" | Ordem não contém exatamente os números 1-6 sem repetição | Use algo como `1-2-3-4-5-6` |
| Pasta `logs/` ausente | Pasta removida manualmente | A aplicação recria a pasta automaticamente ao salvar/listar |

## 15. Estrutura do projeto

```
servo-motor-control-python-arduino/
├── README.md
├── requirements.txt
├── .gitignore
├── logs/                     # posturas salvas (.txt + .json)
├── arduino/
│   └── README.md             # instruções do StandardFirmata
├── src/
│   ├── main.py                # ponto de entrada da aplicação
│   ├── config.py               # mapeamento de pinos e limites
│   ├── models.py                # dataclasses (MotorState, Posture)
│   ├── vector_codec.py           # gerar_vetor / parse_vetor / validações
│   ├── posture_repository.py      # salvar/carregar/listar posturas
│   ├── motion_engine.py            # interpolação e modos seq./simultâneo
│   ├── simulation_engine.py         # estado dos servos virtuais
│   ├── firmata_controller.py         # conexão e controle via Firmata
│   └── ui/
│       ├── main_window.py             # janela principal (3 abas)
│       ├── servo_widget.py             # desenho do servo virtual
│       ├── recording_tab.py             # Aba 1
│       ├── simulation_tab.py             # Aba 2
│       ├── arduino_tab.py                 # Aba 3
│       └── styles.py                       # folha de estilo (QSS)
└── tests/
    ├── test_vector_codec.py
    └── test_posture_repository.py
```

## 16. Testes automatizados

```bash
pytest tests/ -v
```

Cobre a codificação/decodificação do vetor de controle (round-trip),
validações de ângulo/velocidade/ordem/modo e o repositório de posturas
(salvar, listar, carregar).

## 17. Prints da aplicação

> Substitua os arquivos abaixo por screenshots reais antes da entrega.

- `docs/screenshot-aba1.png` — Aba de Gravação
- `docs/screenshot-aba2.png` — Aba de Simulação
- `docs/screenshot-aba3.png` — Aba do Arduino Real
