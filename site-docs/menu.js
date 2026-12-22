// A conta: o get.seele.sh escreve, ao entrar no painel, o cookie NÃO secreto
// `seele_logado=1` com `Domain=.seele.sh` (`src/conta/sessao.ts` do SEELE-SITE,
// o `INDICADOR`), e o tira ao sair. Com ele, o «Abrir no navegador» do rodapé
// vira «Meu painel», como o cabeçalho do get faz. Ele não carrega e-mail nem
// token, e forjá-lo só faz aparecer um link: o painel continua exigindo a sessão
// de verdade, que mora no IndexedDB do get, fora do alcance daqui.

/** O nome do cookie indicador, o mesmo `INDICADOR` do get.seele.sh. */
export const INDICADOR = 'seele_logado';
/** Para onde «Meu painel» leva. */
export const PAINEL = 'https://get.seele.sh/painel/';

/** Se o `document.cookie` traz o indicador com o valor exato «1». */
export function estaLogado(cookies) {
  return String(cookies ?? '').split(';').some((par) => {
    const [nome, ...resto] = par.trim().split('=');
    return nome === INDICADOR && resto.join('=') === '1';
  });
}

/** Troca o link da conta do rodapé por «Meu painel» quando há o indicador. */
export function mostrarAConta(doc) {
  const conta = doc.querySelector('.rodape .proto-conta');
  if (!conta || !estaLogado(doc.cookie)) return false;
  conta.href = PAINEL;
  conta.classList.add('proto-conta--logada');
  conta.setAttribute('aria-label', 'Meu painel (conta conectada)');
  conta.replaceChildren();
  const avatar = doc.createElement('span');
  avatar.className = 'proto-conta__avatar';
  avatar.setAttribute('aria-hidden', 'true');
  const nome = doc.createElement('span');
  nome.className = 'proto-conta__nome';
  nome.textContent = 'Meu painel';
  conta.append(avatar, nome);
  return true;
}

if (typeof document !== 'undefined') mostrarAConta(document);
