// Interface da simulação visual.
// A simulação é feita pelo Python (visual.py); aqui só desenhamos os estados recebidos.

const DESCRICAO_ALG = {
  first: 'usa o primeiro buraco, em ordem de endereço, em que o bloco cabe.',
  best: 'examina todos os buracos e usa o menor em que o bloco cabe.',
  worst: 'examina todos os buracos e usa o maior.',
  next: 'começa a busca no buraco do ponteiro e, ao chegar ao fim, volta ao início.',
};

const DESCRICAO_DEFRAG = {
  init: 'INIT junta todo o espaço livre no início (blocos colados no fim).',
  end: 'END junta todo o espaço livre no fim (blocos colados no início).',
  opt: 'OPT escolhe a posição do buraco único que move menos bytes.',
};

// ---------- estado da tela ----------
let textoRoteiro = '';
let passos = [];
let historico = [{ estado: null, stats: null, resultado: null }];
let atual = 0;     // quantos passos já foram executados
let timer = null;

const $ = id => document.getElementById(id);

// ---------- comunicação com o Python ----------
async function simular() {
  const resposta = await fetch('/api/simular', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ texto: textoRoteiro, alg: $('trocar-alg').value }),
  });
  const dados = await resposta.json();
  clearTimeout(timer);
  timer = null;
  passos = dados.passos;
  historico = dados.historico;
  atual = 0;
  montarLista();
  desenhar();
}

function carregarRoteiro(texto, nome) {
  textoRoteiro = texto;
  $('editor').value = texto;
  $('erro-editor').textContent = '';
  $('nome-arquivo').textContent = nome;
  $('trocar-alg').disabled = false;
  $('trocar-alg').value = '';
  mostrarAba('passos');
  simular();
}

// ---------- abas e editor de roteiro ----------
function mostrarAba(nome) {
  $('painel-passos').hidden = nome !== 'passos';
  $('painel-editor').hidden = nome !== 'editor';
  $('aba-passos').classList.toggle('ativa', nome === 'passos');
  $('aba-editor').classList.toggle('ativa', nome === 'editor');
  if (nome === 'editor') $('editor').focus();
}

function executarEditor() {
  const texto = $('editor').value;
  const temComando = texto.split('\n').some(l => l.trim() && !l.trim().startsWith('#'));
  if (!temComando) {
    $('erro-editor').textContent = 'Digite pelo menos um comando.';
    return;
  }
  carregarRoteiro(texto, 'roteiro digitado');
}

// Baixa o conteúdo do editor como arquivo .cmd
function baixarRoteiro() {
  const arquivo = new Blob([$('editor').value], { type: 'text/plain' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(arquivo);
  link.download = 'roteiro.cmd';
  link.click();
  URL.revokeObjectURL(link.href);
}

function montarLista() {
  $('lista-passos').innerHTML = passos
    .map((p, i) => `<li data-i="${i + 1}"><span class="num">${i + 1}</span><code>${p}</code></li>`)
    .join('');
}

// ---------- navegação (o histórico já vem pronto do Python) ----------
function irPara(passo) {
  atual = Math.max(0, Math.min(passo, passos.length));
  desenhar();
}
const avancar = () => irPara(atual + 1);
const voltar = () => irPara(atual - 1);

// ---------- reprodução automática ----------
function lerIntervalo() {
  const valor = parseFloat($('intervalo').value.replace(',', '.'));
  const valido = valor > 0;
  $('intervalo').style.borderColor = valido ? '' : 'var(--liberado)';
  return valido ? valor : null;
}

function reproduzir() {
  if (!passos.length || !lerIntervalo()) return;
  if (atual >= passos.length) atual = 0;
  agendar();
  desenhar();
}

function agendar() {
  const segundos = lerIntervalo();
  if (!segundos) return pausar();
  timer = setTimeout(() => {
    avancar();
    if (atual >= passos.length) pausar();
    else agendar();
  }, segundos * 1000);
}

function pausar() {
  clearTimeout(timer);
  timer = null;
  desenhar();
}

// Ações manuais pausam a reprodução
const manual = acao => () => { if (timer) pausar(); acao(); };

// ---------- desenho da tela ----------
function corDoId(id) {
  return `hsl(${(230 + (id - 1) * 137.5) % 360}, 58%, 50%)`;
}

function desenhar() {
  const total = passos.length;
  const { estado, stats, resultado: r } = historico[atual];
  const antes = atual > 0 ? historico[atual - 1].estado : null;

  // Cabeçalho do passo
  $('passo').textContent = `Passo ${atual} de ${total}`;
  $('comando-atual').textContent = atual > 0 ? passos[atual - 1] : 'estado inicial';

  document.querySelectorAll('#lista-passos li').forEach(li => {
    const i = Number(li.dataset.i);
    li.className = (i < atual ? 'feito' : '') + (i === atual ? ' atual' : '');
    if (i <= atual && !historico[i].resultado.ok) li.classList.add('falhou');
  });
  document.querySelector('#lista-passos li.atual')?.scrollIntoView({ block: 'nearest' });

  // Botões
  $('btn-voltar').disabled = atual === 0;
  $('btn-reiniciar').disabled = atual === 0;
  $('btn-avancar').disabled = atual >= total;
  $('btn-play').disabled = !total;
  $('btn-play').textContent = timer ? '❚❚ Pausar' : '▶ Reproduzir';

  // Mensagem
  const msg = $('mensagem');
  if (!total) {
    msg.className = 'mensagem neutra';
    msg.textContent = 'Digite um roteiro no editor ou abra um arquivo para começar.';
  } else if (!r) {
    msg.className = 'mensagem neutra';
    msg.textContent = 'Pronto. Use Avançar ou Reproduzir para executar o roteiro.';
  } else {
    msg.className = `mensagem ${r.ok ? 'ok' : 'erro'}`;
    msg.textContent = r.mensagem;
  }

  const marcas = marcasDoPasso(r);
  desenharMapa($('mapa-antes'), antes, marcas.antes);
  desenharMapa($('mapa-depois'), estado, marcas.depois);
  desenharStats(estado, stats);
  desenharBlocos(estado);
  $('detalhes').innerHTML = explicar(r, estado);
}

// Define o que destacar em cada mapa conforme o tipo do passo
function marcasDoPasso(r) {
  const antes = [];
  const depois = [];
  if (!r) return { antes, depois };

  if (r.tipo === 'alloc') {
    r.examinados.forEach((b, i) => {
      const escolhido = r.escolhido && b.inicio === r.escolhido.inicio;
      antes.push({ ...b, classe: escolhido ? 'escolhido' : 'examinado', rotulo: `${i + 1}º${escolhido ? ' escolhido' : ''}` });
    });
    if (r.ok) depois.push({ ...r.bloco, classe: 'escolhido', rotulo: `novo id=${r.bloco.id}` });
  }
  if (r.tipo === 'free' && r.ok) {
    antes.push({ ...r.liberado, classe: 'liberado', rotulo: `liberado id=${r.liberado.id}` });
    const unidos = r.uniu_anterior || r.uniu_posterior;
    depois.push({ ...r.buraco, classe: 'liberado', rotulo: unidos ? 'buracos unidos' : 'livre' });
  }
  if (r.tipo === 'defrag') {
    r.movidos.forEach(m => {
      antes.push({ inicio: m.de, tamanho: m.tamanho, classe: 'movido', rotulo: `id=${m.id}` });
      depois.push({ inicio: m.para, tamanho: m.tamanho, classe: 'movido', rotulo: `id=${m.id} movido` });
    });
  }
  return { antes, depois };
}

function desenharMapa(el, estado, marcas) {
  if (!estado || !estado.iniciada) {
    el.innerHTML = '<div class="vazio">Memória não iniciada.</div>';
    return;
  }
  const total = estado.tamanho;
  const pct = valor => (valor / total) * 100;

  // Segmentos (blocos e buracos)
  const segmentos = estado.blocos.map(b => {
    const livre = b.id === null;
    const largura = pct(b.tamanho);
    const titulo = `${livre ? 'livre' : `id=${b.id}`} @${b.inicio} +${b.tamanho}B`;
    let texto = '';
    if (!livre) {
      if (largura >= 9) texto = `<b>id=${b.id}</b><span>@${b.inicio} · ${b.tamanho}B</span>`;
      else if (largura >= 3) texto = `<b>${b.id}</b>`;
    } else {
      if (largura >= 9) texto = `<span>livre</span><span>@${b.inicio} · ${b.tamanho}B</span>`;
      else if (largura >= 4) texto = `<span>${b.tamanho}B</span>`;
    }
    const cor = livre ? '' : `background:${corDoId(b.id)}`;
    return `<div class="seg ${livre ? 'livre' : ''}" style="left:${pct(b.inicio)}%;width:${largura}%;${cor}" title="${titulo}">${texto}</div>`;
  }).join('');

  // Contornos e rótulos do que mudou
  const areas = marcas.map(m =>
    `<div class="marca-area ${m.classe}" style="left:${pct(m.inicio)}%;width:${pct(m.tamanho)}%"></div>`).join('');
  const rotulos = marcas.map(m =>
    `<span class="rotulo ${m.classe}" style="left:${pct(m.inicio + m.tamanho / 2)}%">${m.rotulo}</span>`).join('');

  // Ponteiro da última alocação (Next Fit)
  const p = pct(estado.ponteiro);
  const alinhamento = p < 5 ? 'translateX(0)' : p > 95 ? 'translateX(-100%)' : 'translateX(-50%)';
  const ponteiro = `<div class="ponteiro" style="left:${p}%;transform:${alinhamento}">ponteiro @${estado.ponteiro}<br>▼</div>`;
  const linhaPonteiro = `<div class="linha-ponteiro" style="left:${p}%"></div>`;

  // Escala de endereços (9 marcas)
  const valores = [...new Set(Array.from({ length: 9 }, (_, i) => Math.round((total * i) / 8)))];
  const escala = valores.map(v => `<span style="left:${pct(v)}%">${v}</span>`).join('');

  el.innerHTML = `
    <div class="faixa">${rotulos}</div>
    <div class="faixa ponteiros">${ponteiro}</div>
    <div class="barra">${segmentos}${areas}${linhaPonteiro}</div>
    <div class="escala">${escala}</div>`;
}

function desenharStats(estado, s) {
  if (!s) {
    $('stats').innerHTML = '<div class="vazio">Sem dados.</div>';
    return;
  }
  $('stats').innerHTML = `
    <div class="stat"><small>Ocupado</small><strong>${s.ocupado} B</strong></div>
    <div class="stat"><small>Livre</small><strong>${s.livre} B</strong></div>
    <div class="stat"><small>Tamanho total</small><strong>${s.total} B</strong></div>
    <div class="stat"><small>Buracos</small><strong>${s.buracos}</strong></div>
    <div class="stat"><small>Maior buraco</small><strong>${s.maior_buraco} B</strong></div>
    <div class="stat"><small>Ponteiro</small><strong>@${estado.ponteiro}</strong></div>
    <div class="stat largo"><small>Uso efetivo</small><strong>${s.uso.toFixed(2)}%</strong>
      <div class="uso-barra"><div style="width:${s.uso}%"></div></div></div>`;
}

function desenharBlocos(estado) {
  const ativos = estado && estado.iniciada ? estado.blocos.filter(b => b.id !== null) : [];
  if (!ativos.length) {
    $('blocos').innerHTML = '<div class="vazio">Nenhum bloco alocado.</div>';
    return;
  }
  const linhas = ativos.map(b => `
    <tr><td><i class="cor" style="background:${corDoId(b.id)}"></i>${b.id}</td>
    <td>@${b.inicio}</td><td>${b.tamanho} B</td><td>@${b.inicio + b.tamanho - 1}</td></tr>`).join('');
  $('blocos').innerHTML = `<table><tr><th>Id</th><th>Início</th><th>Tamanho</th><th>Fim</th></tr>${linhas}</table>`;
}

// Texto explicando o passo atual
function explicar(r, estado) {
  if (!r) return '<p class="nao-cabe">Nenhum passo executado ainda.</p>';
  if (r.tipo === 'erro') return `<p>${r.mensagem}</p>`;

  if (r.tipo === 'init') {
    return `<p>Memória de ${estado.tamanho} bytes criada com um único buraco livre. Os ids recomeçam em 1 e o ponteiro volta para @0.</p>`;
  }

  if (r.tipo === 'alloc') {
    let html = `<p>${r.nome_alg} ${DESCRICAO_ALG[r.alg]}`;
    if (r.alg === 'next') html += ` Ponteiro antes da busca: @${r.ponteiro_antes}.`;
    html += `</p><p>Pedido: ${r.pedido} bytes. Buracos examinados, na ordem:</p>`;
    if (!r.examinados.length) html += '<p class="nao-cabe">Não há buracos livres.</p>';
    else {
      html += '<ul>' + r.examinados.map((b, i) => {
        const cabe = b.tamanho >= r.pedido;
        const escolhido = r.escolhido && b.inicio === r.escolhido.inicio;
        return `<li>${i + 1}º @${b.inicio} +${b.tamanho}B: <span class="${cabe ? 'cabe' : 'nao-cabe'}">${cabe ? 'cabe' : 'não cabe'}</span>${escolhido ? ' (escolhido)' : ''}</li>`;
      }).join('') + '</ul>';
    }
    if (r.ok) {
      const sobra = r.escolhido.tamanho - r.bloco.tamanho;
      html += `<p>Bloco id=${r.bloco.id} criado em @${r.bloco.inicio} +${r.bloco.tamanho}B`;
      html += sobra ? `; sobra livre de ${sobra}B em @${r.bloco.inicio + r.bloco.tamanho}.` : '; o buraco foi usado por inteiro.';
      html += ` Ponteiro agora em @${estado.ponteiro}.</p>`;
    } else {
      html += `<p>${r.mensagem}. A memória não foi alterada.</p>`;
    }
    return html;
  }

  if (r.tipo === 'free') {
    if (!r.ok) return `<p>${r.mensagem}. A memória não foi alterada.</p>`;
    const l = r.liberado;
    let uniao = 'Não havia buracos vizinhos, então não houve coalescência.';
    if (r.uniu_anterior && r.uniu_posterior) uniao = 'Coalescência: unido ao buraco anterior e ao posterior.';
    else if (r.uniu_anterior) uniao = 'Coalescência: unido ao buraco anterior.';
    else if (r.uniu_posterior) uniao = 'Coalescência: unido ao buraco posterior.';
    return `<p>Bloco id=${l.id} (@${l.inicio} +${l.tamanho}B) liberado.</p>
      <p>${uniao} Buraco resultante: @${r.buraco.inicio} +${r.buraco.tamanho}B.</p>`;
  }

  if (r.tipo === 'defrag') {
    let html = `<p>${DESCRICAO_DEFRAG[r.opcao]}`;
    if (r.opcao === 'opt') html += ` Melhor k=${r.k}: os ${r.k} primeiros blocos ficam no início e os demais no fim.`;
    html += '</p>';
    html += r.movidos.length
      ? '<ul>' + r.movidos.map(m => `<li>id=${m.id}: @${m.de} → @${m.para} (${m.tamanho}B)</li>`).join('') + '</ul>'
      : '<p>Nenhum bloco precisou ser movido.</p>';
    html += `<p>Blocos movidos: ${r.movidos.length} | Memória deslocada: ${r.bytes} B. Ponteiro voltou para @0.</p>`;
    return html;
  }
  return '';
}

// ---------- eventos ----------
$('btn-avancar').onclick = manual(avancar);
$('btn-voltar').onclick = manual(voltar);
$('btn-reiniciar').onclick = manual(() => irPara(0));
$('btn-play').onclick = () => (timer ? pausar() : reproduzir());
$('trocar-alg').onchange = simular;
$('aba-passos').onclick = () => mostrarAba('passos');
$('aba-editor').onclick = () => mostrarAba('editor');
$('btn-executar').onclick = executarEditor;
$('btn-baixar').onclick = baixarRoteiro;
$('editor').addEventListener('keydown', e => {
  if (e.key === 'Enter' && e.ctrlKey) executarEditor();
});

$('lista-passos').onclick = e => {
  const li = e.target.closest('li');
  if (li) manual(() => irPara(Number(li.dataset.i)))();
};

// Abrir arquivo
function lerArquivo(arquivo) {
  if (arquivo) arquivo.text().then(texto => carregarRoteiro(texto, arquivo.name));
}
$('arquivo').onchange = e => {
  lerArquivo(e.target.files[0]);
  e.target.value = '';
};

// Exemplos (lidos da pasta roteiros/ pelo Python)
let exemplos = [];
fetch('/api/exemplos').then(r => r.json()).then(lista => {
  exemplos = lista;
  lista.forEach((ex, i) => $('exemplos').add(new Option(ex.nome, i)));
});
$('exemplos').onchange = e => {
  const ex = exemplos[e.target.value];
  if (ex) carregarRoteiro(ex.texto, ex.nome);
  e.target.value = '';
};

// Arrastar e soltar
let contadorArraste = 0;
document.addEventListener('dragenter', e => { e.preventDefault(); contadorArraste++; $('soltar').classList.add('ativo'); });
document.addEventListener('dragleave', () => { if (--contadorArraste === 0) $('soltar').classList.remove('ativo'); });
document.addEventListener('dragover', e => e.preventDefault());
document.addEventListener('drop', e => {
  e.preventDefault();
  contadorArraste = 0;
  $('soltar').classList.remove('ativo');
  lerArquivo(e.dataTransfer.files[0]);
});

// Atalhos de teclado
document.addEventListener('keydown', e => {
  if (['INPUT', 'SELECT', 'TEXTAREA'].includes(document.activeElement.tagName)) return;
  if (e.key === 'ArrowRight') manual(avancar)();
  else if (e.key === 'ArrowLeft') manual(voltar)();
  else if (e.key === ' ') { e.preventDefault(); $('btn-play').click(); }
  else if (e.key.toLowerCase() === 'r') manual(() => irPara(0))();
});

desenhar();
