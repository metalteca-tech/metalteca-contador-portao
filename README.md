# Contador de pessoas e carros no portão da oficina

Câmera IP no portão + IA **local** contando quem entra e quem sai — pessoa e carro — sem reconhecimento facial e sem ler placa. Passou do limite que você programou, chega alerta no celular. Tudo roda no seu mini PC, na sua rede: o vídeo fica no seu SSD, sem nuvem.

Projeto do [@metalteca](https://www.instagram.com/metalteca/) — ferramentas, máquinas e kits DIY explicados sem jogar dinheiro fora.

## Como funciona

```
Câmera IP externa (RTSP/PoE) ──► switch PoE ──► mini PC
                                                  ├─ Frigate: detecta pessoa/carro
                                                  ├─ Home Assistant: contador, limite e alerta
                                                  └─ Mosquitto (MQTT): liga os dois
Sensor de ruído (opcional) ─────────────────────► Home Assistant
```

- **Frigate** detecta `person` e `car` no substream leve da câmera e grava só os eventos.
- **Home Assistant** mantém os contadores, compara com o limite programável e manda o alerta pro celular.
- **`contador_portao/`** é a lógica própria de contagem por cruzamento de linha (tracking simples por centro da caixa), com simulador e testes que rodam sem câmera. Serve pra estudar, calibrar e usar direto no RTSP sem Frigate, se preferir.

## Lista de materiais

1. Câmera IP externa RTSP/PoE — IP66, lente 2,8 mm, 1080p com substream
2. Mini PC Intel N100 — 8 GB de RAM ou mais
3. Switch PoE 4 portas — 802.3af, alimenta a câmera no cabo
4. SSD 256 GB ou mais — gravação local só dos eventos (se o mini PC já vier com SSD, pular)
5. Sensor de ruído (opcional) — mede dB, não grava som
6. Cabo de rede Cat5e/Cat6 + fonte/nobreak pro kit não cair

Kit mínimo: itens 1, 2 e 3. Completo: + sensor de ruído, 2ª câmera e nobreak.

> Não compra câmera fechada de aplicativo: sem RTSP, não entra no projeto.

### Altura da câmera × largura do portão (lente 2,8 mm)

| Portão | Altura da câmera | Distância até a linha |
|---|---|---|
| até 3 m | 2,5 m | 4 m |
| 3–4,5 m | 3,0 m | 5 m |
| 4,5–6 m | 3,5 m | 7 m |

Portão maior que 6 m: 2 câmeras.

## Instalação

Pré-requisito: mini PC com Docker e Docker Compose, câmera na mesma rede.

```sh
git clone https://github.com/metalteca-tech/metalteca-contador-portao.git
cd metalteca-contador-portao
cp .env.example .env   # preencha IP, usuário e senha da câmera
```

1. Edite `frigate/config.yml`: troque o IP e o caminho do substream (`/sub`, `/main`) pelos da sua câmera. A senha vem do `.env`, nunca fica no código.
2. Suba os serviços:

   ```sh
   docker compose up -d
   ```

3. Frigate: `http://IP-DO-MINI-PC:8971` — confira se a câmera `portao` detecta pessoa/carro.
4. Home Assistant: `http://IP-DO-MINI-PC:8123` — crie sua conta, instale a integração **Frigate** (via HACS) e o app no celular.
5. Cole os ajudantes de `homeassistant/helpers.yaml` no `configuration.yaml` (ou crie pela interface) e as automações de `homeassistant/automations.yaml`, trocando `notify.mobile_app_SEU_CELULAR` pelo serviço do seu aparelho.
6. Ajuste os limites (pessoas, carros, dB) nos ajudantes. Pronto: passou do limite, alerta no celular.

## Calibração da linha de contagem

1. No Frigate, abra a câmera `portao` e desenhe a zona `linha_portao` sobre a passagem do portão (faixa estreita onde todo mundo cruza). Copie as coordenadas pra `frigate/config.yml`.
2. Passe pelo portão umas 10 vezes, a pé e de carro, e confira os contadores no Home Assistant.
3. Contou dobrado ou falhou? Ajuste altura/ângulo pela tabela acima, suba o `threshold` do objeto no Frigate ou estreite a zona. Grupo grudado continua sendo o caso difícil — ver limites abaixo.
4. No script Python, a linha é o parâmetro `linha` de `ContadorLinha` (coordenadas 0–1); `inverter=True` troca o sentido de entrada.

## Testar sem câmera

A lógica de contagem não precisa de nada instalado (Python 3.10+):

```sh
python3 -m unittest discover -s tests -v   # testes automatizados
python3 -m contador_portao.simulador       # 3 entram, 1 sai, alerta no limite
```

## Contador direto no RTSP (sem Frigate)

```sh
pip install -r requirements-opcional.txt
CAMERA_RTSP_URL='rtsp://USUARIO:SENHA@192.168.1.50:554/sub' \
  python3 -m contador_portao.app_rtsp --limite 6
```

Usa YOLO (ultralytics) pra detectar pessoa/carro e a mesma lógica de cruzamento de linha dos testes.

## Limites honestos

- **É alerta, não prova.** Grupo grudado, noite e chuva fazem a contagem errar. Não use sozinho pra cobrar ou acusar ninguém.
- **Câmera só externa e avisada.** Avise no local (e no anúncio, se for aluguel). Nada de câmera escondida.
- **Sem reconhecimento facial, sem ler placa.** O sistema conta presença, não identifica quem é.
- **Troque a senha padrão da câmera** e não exponha Frigate/Home Assistant direto na internet: acesso remoto só por VPN/Tailscale.
- Mini PC N100 aguenta 1–4 câmeras de baixo movimento detectando em CPU. Mais câmeras ou movimento pesado pede acelerador (Coral/iGPU).

## Estrutura do repositório

```
contador_portao/   lógica de contagem + simulador + app RTSP
tests/             testes automatizados da lógica (sem câmera)
frigate/           config do Frigate (câmera portao, zonas, objetos)
homeassistant/     ajudantes e automações (contador, limite, alerta, ruído)
mosquitto/         broker MQTT
docker-compose.yml Frigate + Home Assistant + Mosquitto
```

## Licença

MIT — use, adapte e monte o seu.
