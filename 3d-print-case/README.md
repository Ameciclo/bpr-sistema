# Saddle IoT 18650 · V0.2 · cabeça transversal

Revisão de prototipagem (mm), desenvolvida a partir da geometria da V0.1. O corpo inferior, as duas abraçadeiras, o fecho, o contato negativo e o canal de fio mantêm a mesma geometria. O CAD da V0.2 preserva a geometria do corpo (o STL foi tessellado com tolerância mais fina).

## O que mudou

- **XIAO deitado**: plano do PCB paralelo ao teto da tampa e perpendicular ao eixo da bateria. Componentes/chip voltados para o teto, soldas e resistores voltados para a divisória, sem trilhos nas bordas longas do PCB. O apoio é dado por quatro pequenas referências na face superior, próximas das extremidades curtas, com duas travas fixas no lado USB e duas cantilever no lado oposto. Conferir as regiões livres na placa real. O ponto de referência é a face superior do PCB e a altura disponível acima do PCB para o componente mais alto.
- **Divisória removível**, peça interna pequena de 1,6 mm: isola fisicamente o contato positivo da placa eletrônica, incorpora as guias retangulares e o poço de solda para o contato positivo. Encaixa por orelhas rampadas em nichos cegos da tampa e batentes superiores; a força da mola transmite-se aos batentes, não ao PCB. A divisória tem abertura deslocada para o fio positivo e um recorte periférico para o negativo. Não constitui isolamento elétrico qualificado nem barreira estanque.
- Região inferior do PCB: **3,5 mm de altura livre** e envelope nominal de 22,9 mm de largura (17,5 + 2 × 2,7). Resistores e soldas com volumes irregulares têm folga; meça-os. A posição das travas de extremidade pode ser modificada por parâmetro, evitando regiões com solda.
- **USB-C lateral**, largura 12,6 × altura 6,6 mm, alinhado ao conector da placa. A carga/manutenção não exige levantar a tampa e desconectar o positivo. Pequeno tampão TPU removível, flange apoiada na superfície e aba de puxar. Verificar a operação com o cabo real, porta real e tampão; se o tampão for frouxo ou não proteger contra respingos, redesenhar. Não vedar permanentemente o USB. Não há ensaio de estanqueidade.
- FPC exterior de 10 × 30 mm no lado −Y do corpo, longe da face dos trilhos (+Y). A face existente é plana: não há mudança no corpo. Furo lateral na tampa de Ø3,2 mm para passagem do conector/coaxial, a ser selado e provido de alívio de tração após instalação. Conferir se o conector passa no furo real; não tracionar o cabo. Como o FPC fica perto do metal da bateria mesmo do lado externo, testar RF **antes** de colar; seguir o afastamento especificado pelo fabricante da antena. Se o FPC não for apropriado à exposição exterior, proteger com película dielétrica adequada sem prejudicar a antena, e assegurar instalação/vedação apropriadas. Deixar folga de serviço para remover a cabeça sem forçar o coaxial.
- São duas peças principais, um cartucho interno e um pequeno tampão flexível opcional. A divisória foi separada da tampa intencionalmente: uma prateleira fixa fechada impediria introduzir e retirar a placa com a orientação desejada. Evita parafusos e cola na fixação principal.

## Arquivos

- `parameters.json` — parâmetros dimensionais editáveis.
- `enclosure.py` — CAD paramétrico (CadQuery 2.7); gera STL, STEP e métricas.
- `render_views.py` — vistas geradas da própria geometria.
- `validate_exports.py` — validação computacional dos arquivos exportados.
- `output/01_body_v02.stl` — corpo (mesma geometria da V0.1), PETG/ASA.
- `output/02_head_v02.stl` — cabeça, PETG/ASA, teto na mesa.
- `output/03_insulating_separator_v02.stl` — cartucho de contato positivo, PETG/ASA, separador plano na mesa, guias para cima.
- `output/04_usb_cover_TPU_v02.stl` — tampão de USB, TPU, flange na mesa; não fatiar em PETG rígido.
- STEP separados; `05_assembled_v02.step` e `06_exploded_v02.step` — montagens de visualização. Não imprimir a montagem.
- Pranchas 07 a 10: montagem, corte, cabeça explodida e detalhe suportes/USB.
- `metrics.json` — volume e dimensões; `validation.json` — checagens.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install cadquery==2.7.0 matplotlib numpy
python enclosure.py parameters.json output
python render_views.py parameters.json output
python validate_exports.py output
```

Modelos eletrônicos são **envelopes aproximados**, não modelos dos fornecedores. Em caso de diferenças na dimensão da PCB, medir o componente mais alto na face dos chips, a posição do USB-C, a espessura real da PCB, o envelope de solda, conector FPC e contato positivo. A geometria dos encaixes não deve pressionar resistores, componentes, soldas, pads ou conector. O ajuste de `xiao_clip_x` e `xiao_top_component_height` é especialmente relevante. O código preserva a seção original da tampa; uma PCB de largura maior requer alterar primeiro a seção da cabeça e o encaixe de sobreposição.

## Sequência mecânica de montagem com bateria ausente

1. Testar o ajuste de corpo/tampa, cartucho/tampa e USB com modelos inertes. Ajustar tolerância ao bico e material da impressora.
2. Introduzir XIAO na boca aberta da tampa com chips voltados ao teto: inserir primeiro a extremidade USB nas duas travas curtas dianteiras, alinhar a porta com a janela, pressionar gentilmente a extremidade oposta sob os dois ganchos. Não forçar; se a flexão necessária for excessiva, alterar as folgas, imprimir novamente, ou prender a placa com pequeno ponto removível de material isolante apropriado em região livre. Nenhum apoio deve comprimir a solda inferior. Estão previstas pequenas áreas de apoio nas extremidades curtas; não se sabe ainda se a variante específica do XIAO tem componentes nesses pontos.
3. Testar a inserção de um cabo USB-C desligado e o tampão solto. A porta pode ficar ligeiramente retraída; ajustar o parâmetro `xiao_usb_setback` após medir o cabo real.
4. Soldar o fio ao contato positivo solto, sem célula presente. Deslizar a chapa sob os lábios do pequeno cartucho; conferir o ressalto, poço da solda e respiro da célula. O cartucho, fora da caixa, permite fácil acesso a essa operação.
5. Encaminhar os fios isolados pelos recortes da divisória; separar fisicamente condutores expostos. Empurrar o cartucho para dentro da tampa, até as quatro orelhas prenderem nos nichos; o contato fica voltado para a bateria. Verificar que as soldas e resistores têm espaço e que nenhuma força é transmitida ao PCB. Para manutenção, liberar os encaixes com ferramenta plástica, sem forçar fios.
6. Instalar a antena provisoriamente na face exterior; passar o coaxial pelo furo da tampa e conectar na placa. Usar alívio de tração e vedação apropriada, mantendo folga de serviço suficiente para desencaixar a tampa. A antena exterior e a entrada do cabo precisam de proteção adequada ao ambiente.
7. O contato negativo e a inserção lateral de 3,5 mm no fundo do corpo permanecem como na V0.1. Instalar o contato pré-cabeado com pinça comprida não metálica; verificar continuamente se a mola e placa estão firmes. O fio deve ficar dentro do canal, sem interferir na célula. A fita de extração não condutiva pode ficar na periferia da célula, nunca sobre terminais, respiros ou interferindo na pressão da mola.
8. Com célula inerte, confirmar que a tampa prende independentemente da cola, a divisória apoia nos batentes e o contato positivo alinha. O canal de alívio de pressão na junta existente deve permanecer desobstruído; vedação externa removível somente no restante da junta.
9. Antes de instalar a célula energizada, verificar proteção, polaridade, isolamento, resistência de contato, carga/descarga, vibração e temperatura de todo o sistema. Testar a resposta RF e exposição à água sem eletrônica energizada. Não instalar no selim nem carregar sem validar o conjunto.

## Impressão e limites

PETG/ASA, bico 0,4, camada 0,2; 4–5 perímetros e boa união de camadas. Cabeça com teto na mesa, divisória com face plana na mesa, tampão TPU com flange na mesa. Checar a prévia do fatiador e aplicar suportes locais se as pequenas pontes/ganchos necessitarem; o corpo pode precisar de brim. Atenção à flexibilidade e fadiga dos ganchos. Impressão FDM não garante estanqueidade.

O protótipo não foi fisicamente testado quanto a chuva, vibração, fadiga, choques, RF, segurança elétrica ou térmica. O percurso de alívio de pressão não é uma contenção para falha térmica. A antena externa e o tampão são novos pontos de exposição; vedar a entrada do cabo, mas não o respiro. Não carregar se estiver molhado, não carregar na bicicleta ou sem supervisão. O acesso físico ao USB-C não comprova compatibilidade elétrica da carga: conferir a variante do XIAO, célula e circuito de proteção/PMIC. Usar proteção adequada à célula e ao ambiente, não soldar diretamente na bateria, não usar bateria danificada e respeitar datasheet de carga. Não energizar até validar.

Fonte para exemplo de XIAO ESP32-S3 (não confirma qual variante o usuário usa): https://wiki.seeedstudio.com/pt-br/xiao_esp32s3_getting_started/ e https://files.seeedstudio.com/wiki/XIAO/Seeed_Studio_XIAO_ESP32-S3_Series_Datasheet-26.11.3.pdf.
