// O menu do cabeçalho comum no celular (o mesmo do get.seele.sh): alterna .aberto, e Esc fecha
// e devolve o foco ao botão. Arquivo próprio, e não <script> embutido, porque a CSP daqui só
// aceita script-src 'self'.
const botao = document.querySelector('.proto-menu');
const menu = document.getElementById('links-principais');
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
