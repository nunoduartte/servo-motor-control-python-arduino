# Configuração do Arduino Uno (Firmata)

Este projeto **não usa um sketch customizado**. Toda a lógica de controle
(interpolação, velocidade, ordem, modo sequencial/simultâneo) vive no lado
Python. O Arduino só precisa rodar o firmware padrão **StandardFirmata**,
que interpreta comandos genéricos enviados pela porta serial.

## Passo a passo para carregar o StandardFirmata

1. Instale a [Arduino IDE](https://www.arduino.cc/en/software) (versão 1.8+
   ou 2.x).
2. Conecte o Arduino Uno ao computador via cabo USB.
3. Abra a Arduino IDE.
4. No menu superior, vá em:

   ```
   Arquivo > Exemplos > Firmata > StandardFirmata
   ```

5. Selecione a placa correta em `Ferramentas > Placa > Arduino Uno`.
6. Selecione a porta correta em `Ferramentas > Porta`.
7. Clique em **Carregar** (ícone de seta para a direita).
8. Aguarde a mensagem "Carregado" / "Done uploading".

Pronto — o Arduino agora está pronto para ser controlado pelo script Python
via `pyfirmata2`, sem necessidade de novo upload a cada mudança de lógica.

## Ligação física dos servomotores

| Motor | Pino Arduino |
|-------|--------------|
| M1    | 3            |
| M2    | 5            |
| M3    | 6            |
| M4    | 9            |
| M5    | 10           |
| M6    | 11           |

Todos esses pinos suportam PWM no Arduino Uno, necessário para o controle de
servomotores via Firmata (`d:<pino>:s`).

**Importante sobre alimentação:** não alimente os 6 servomotores diretamente
pelo pino 5V do Arduino — a corrente total pode ultrapassar a capacidade da
placa. Use uma fonte externa de 5V-6V para os servos, compartilhando o GND
com o Arduino.

## Observações

- Não é necessário reprogramar o Arduino ao alterar posturas, velocidades ou
  ordens de execução — tudo isso é enviado dinamicamente via Firmata pelo
  script Python (`src/firmata_controller.py`).
- Se precisar reverter o Arduino para outro uso, basta carregar outro sketch
  normalmente pela IDE.
