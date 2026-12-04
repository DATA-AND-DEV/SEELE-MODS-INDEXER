// O menu do cabeçalho comum no celular (o mesmo do get.seele.sh): alterna .aberto, e Esc fecha
// e devolve o foco ao botão. Arquivo próprio, e não <script> embutido, porque a CSP daqui só
// aceita script-src 'self'.
//
// E a conta: o get.seele.sh escreve, ao entrar no painel, o cookie NÃO secreto
// `seele_logado=1` com `Domain=.seele.sh` (`src/conta/sessao.ts` do SEELE-SITE,
// o `INDICADOR`), e o tira ao sair. Com ele, o «Abrir no navegador» do cabeçalho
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

/** Troca o link da conta do cabeçalho por «Meu painel» quando há o indicador. */
export function mostrarAConta(doc) {
  const conta = doc.querySelector('.proto-header .proto-conta');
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

const botao = typeof document !== 'undefined' ? document.querySelector('.proto-menu') : null;
const menu = typeof document !== 'undefined' ? document.getElementById('links-principais') : null;
if (botao && menu) {
  botao.addEventListener('click', () => {
    const aberto = menu.classList.toggle('aberto');
    botao.setAttribute('aria-expanded', String(aberto));
  });
  menu.addEventListener('click', (evento) => {
    if (evento.target.closest('a')) {
      menu.classList.remove('aberto');
      botao.setAttribute('aria-expanded', 'false');
    }
  });
  document.addEventListener('keydown', (evento) => {
    if (evento.key === 'Escape' && menu.classList.contains('aberto')) {
      menu.classList.remove('aberto');
      botao.setAttribute('aria-expanded', 'false');
      botao.focus();
    }
  });
}
