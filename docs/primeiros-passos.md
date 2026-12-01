# Primeiros passos no SEELE 1.2.0

Use o aplicativo de computador para hospedar um servidor. Quem recebe o convite pode participar pelo aplicativo ou pelo navegador, inclusive no celular.

## Instalar

Baixe o instalador para o seu computador. Os arquivos e as somas de verificação (`SHA256SUMS`) estão na [publicação da versão 1.2.0](https://github.com/DATA-AND-DEV/SEELE-RELEASES/releases/tag/v1.2.0).

- **Mac com Apple Silicon** — Abra `SEELE_1.2.0_aarch64.dmg` e arraste o SEELE para Aplicativos.
- **Windows x64** — Abra `SEELE_1.2.0_x64-instalador.exe` e siga as instruções do instalador.
- **Navegador ou celular** — Para participar sem instalar, abra o link de navegador que recebeu ou acesse [seele.sh](https://seele.sh/).

O ícone do SEELE é o mascote do site. Ele aparece no Dock e no Finder do Mac, no instalador, no menu Iniciar e na barra de tarefas do Windows.

## Hospedar

1. Abra o SEELE no computador e escolha **HOSPEDAR AQUI**. Se aparecer a lista de servidores salvos, selecione um deles para voltar a hospedá-lo ou escolha **NOVO SERVIDOR**.
2. Ao criar um servidor, dê um nome a ele e escolha quem pode entrar. **COM A SUA APROVAÇÃO** permite conferir cada pedido. **COM SENHA** permite a entrada de quem souber a senha. Nesse caso, escolha uma com pelo menos oito caracteres.
3. Confirme em **HOSPEDAR**. Em **A PORTA**, copie o **CONVITE** para quem usa o aplicativo ou o link **NAVEGADOR** para quem entra pela web. Se o servidor tiver senha, envie-a separadamente.
4. Mantenha o aplicativo aberto e o computador conectado enquanto o grupo estiver usando o servidor. Se escolheu aprovar as entradas, confira os pedidos no aplicativo.

Quando o servidor usa o serviço de encontro padrão do SEELE, **A PORTA** mostra o convite curto (`seele://XXXXX-XXXXX-XXXXX-XXXXX`), o link curto do navegador (`https://seele.sh/#XXXXX-XXXXX-XXXXX-XXXXX`) e o código do servidor. Você pode ditar o código em quatro grupos de cinco símbolos.

Logo abaixo ficam o **CONVITE COMPLETO** e o **LINK COMPLETO DO NAVEGADOR**. Envie o formato completo correspondente a quem usa uma versão anterior à 1.2.0. Nos servidores com endereço público direto, **A PORTA** mostra apenas os formatos completos.

## Entrar num servidor

- **No aplicativo**, abra o SEELE, cole o convite `seele://` curto ou completo na tela inicial e escolha **CONECTAR**. O mesmo campo aceita o link do navegador ou só o código do servidor.
- **No navegador ou no celular**, abra o link HTTPS que quem hospeda copiou de **A PORTA → NAVEGADOR** e escolha **ENTRAR**. Se recebeu o convite curto `seele://` ou só o código do servidor, cole-o no campo **O link que alguém te mandou** em [seele.sh](https://seele.sh/) e escolha **CONECTAR**. Se uma aba antiga disser que o link está incompleto, abra o HTTPS em uma aba nova. Como alternativa, use **LINK COMPLETO DO NAVEGADOR**, disponível na mesma tela de quem hospeda.

Aguarde a aprovação, se o servidor a exigir. Se o servidor pedir senha, use o campo **SENHA DO SERVIDOR** e confirme em **ENTRAR COM A SENHA**. Se a entrada continuar recusada, confirme a senha com quem hospeda ou peça um convite novo.

O servidor precisa estar ligado e as duas redes precisam permitir a conexão direta. Se a ligação falhar, confira primeiro se quem hospeda está conectado. Em redes que impedem o caminho direto, o SEELE não usa um retransmissor para contornar o bloqueio.

## Ajustar o microfone

Na primeira instalação no computador, o microfone começa sempre aberto. Quem já usava o SEELE conserva a configuração anterior. No navegador e no celular, o padrão é abrir quando você fala.

Use **CONFIGURAÇÕES · MICROFONE E SOM** para escolher entre microfone sempre aberto, ativação por voz e tecla de falar. O botão de mudo permite interromper o envio de som na sala.
