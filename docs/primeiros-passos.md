# Primeiros passos no SEELE 2.0

Instale o aplicativo no computador para criar e hospedar um servidor. Quem recebe o convite entra pelo aplicativo, pelo navegador ou pelo celular, sem instalar nada.

## Instalar

Baixe o instalador para o seu computador. Os arquivos e as somas de verificação (`SHA256SUMS`) estão na [publicação da versão 2.0.0](https://github.com/DATA-AND-DEV/SEELE-RELEASES/releases/tag/v2.0.0).

- **Mac com Apple Silicon**: abra `SEELE_2.0.0_aarch64.dmg` e arraste o SEELE para Aplicativos.
- **Windows x64**: abra `SEELE_2.0.0_x64-instalador.exe` e siga as instruções do instalador. Para usar sem instalar, há a versão portátil `SEELE_2.0.0_x64-portatil.tar.gz`.
- **Linux x64 (Debian e Ubuntu)**: instale `SEELE_2.0.0_amd64.deb`. No Linux, o aplicativo ainda não compartilha a tela.
- **Navegador ou celular**: para entrar sem instalar, abra o link que você recebeu ou acesse [seele.sh](https://seele.sh/).

O ícone do SEELE agora é a Chama, em todos os sistemas e na aba do navegador.

Quem já usa a 1.2 pode atualizar: a sua identidade, os seus servidores e os seus amigos continuam. Aplicativos 1.2 e 2.0 conversam entre si num servidor comum; só o servidor cego exige a 2.0.

## Hospedar

1. Abra o SEELE no computador e escolha **Hospedar aqui**. Você também chega lá pelo botão **+**, em **Criar um servidor**. Se aparecer a lista de servidores salvos, escolha um deles para hospedá-lo de novo ou escolha **Novo servidor**.
2. Em **Preparar este servidor**, dê um nome ao servidor e escolha **Quem pode entrar**. **Com a sua aprovação**: cada pessoa pede para entrar e você aprova uma vez. **Com senha**: quem tem a senha entra direto. A senha não vai no link; mande-a à parte.
3. Confirme em **Hospedar**. O SEELE põe o servidor no ar e entra nele.
4. Para chamar pessoas, clique no nome do servidor e escolha **Convidar pessoas**. Copie o **Link de convite** ou o **Código curto**, que dá para ditar.
5. Deixe o aplicativo aberto e o computador ligado enquanto o grupo estiver usando o servidor. Se escolheu aprovar as entradas, os pedidos aparecem em **Pedidos para entrar**, no mesmo menu.

Na mesma tela de **Pedidos para entrar** ficam os **Convites**. Em **Criar convite**, escolha quantas pessoas o convite deixa entrar, por quanto tempo ele vale e se quem chega por ele entra direto ou espera a sua aprovação. O padrão é 7 dias, entrando direto. Um uso é uma pessoa: quem volta com o mesmo link não gasta outro. Cada convite pode ser desativado na lista.

Para o grupo ficar no ar sem depender do computador de ninguém, instale um servidor numa VPS. O guia é [Servidor cego numa VPS](servidor-na-vps.md).

## Entrar num servidor

- **No aplicativo**, clique no botão **+**, escolha **Entrar com um convite**, cole o link ou digite o código que recebeu e escolha **Ver servidor**. Confira a prévia e escolha **Entrar**.
- **No navegador ou no celular**, abra o link que recebeu. Se recebeu só o código, abra [seele.sh](https://seele.sh/), cole o código e escolha **Conectar**.

Se o servidor pedir aprovação, aguarde quem hospeda aprovar. Se ele pedir senha, digite a senha que recebeu à parte e escolha **Entrar com a senha**.

Para mudar de sala entre servidores, basta clicar na sala do outro servidor: você sai da chamada de antes e entra na nova, e o servidor anterior continua aberto para o texto. O painel acima do seu nome mostra em que sala e em que servidor você está falando.

Quando a conexão direta não abre, a chamada pode passar por um retransmissor na sua conta da Cloudflare ou pelo computador de um amigo que deixou isso ligado. As duas opções ficam em **Configurações › Rede** e vêm desligadas.

## Ajustar o microfone

Abra as suas **Configurações** (junto ao seu nome) e vá a **Microfone e som**. Escolha entre **Sempre aberto**, **Ao falar** e **Segurar tecla**. O botão de mudo interrompe o envio de som na sala.

Se alguém reclamar da sua voz, use **Copiar diagnóstico** na mesma tela: o registro da última chamada vai para a área de transferência, e nada sai do computador sozinho.

## Usar a conta (opcional)

A conta com e-mail e senha serve para ser a mesma pessoa em outros aparelhos: o mesmo código e as mesmas listas de servidores, amigos e preferências. Ela fica em **Configurações › Conta** e não cobra nada. Sem conta, tudo continua funcionando.

Guarde as 24 palavras de recuperação. Elas trocam a senha e devolvem a identidade se você esquecer a senha. Quem perde a senha e as 24 palavras perde a identidade.
