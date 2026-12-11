/* ══ Diccionarios de la app (español = idioma de origen, ya está en el HTML y en el JS). ══
   Claves: · data-i18n="clave" del HTML (las de Forja ya vienen en I18N_BASE de 65-i18n.js; aquí solo las de esta app)
           · la propia frase en español para t('…') del JS
   Si falta una traducción, la app muestra el español y la prueba i18nFaltan() lo señala: no publiques con huecos.
   Los valores del HTML pueden llevar etiquetas (<b>, <em>, <li>…); nunca metas aquí datos de la persona. ══ */
const I18N = {
  en: {
    'title': {{TITLE_EN}},
    'hero.eyebrow': {{EYEBROW_EN}}, 'hero.h1': {{H1_EN}}, 'hero.lede': {{LEDE_EN}},
    's.empezar': 'Start', 's.ejemplo': 'See an example', 'Descargar': 'Download', 'Material': 'Material', 'Resultado': 'Result',
    's.j1b': 'You provide the material', 's.j1s': 'You write or upload what you want to analyse.', 's.j2b': 'The AI proposes', 's.j2s': 'Every claim is checked by code against your material.', 's.j3b': 'You decide and download', 's.j3s': 'You review the result and export it.',
    's.zl': '<li>Your material and your results, stored in this browser</li><li>Your AI key</li><li>The checks and the downloads</li>',
    's.zn': '<li>The text you decide to analyse, with personal data masked</li><li>Before the first send you see what goes out</li>',
    's.paso1': 'Step 1 of 2', 's.material': 'Your material', 's.material.lede': 'Write or paste the text. The AI will propose the key points with a literal quote from your text, and the code will check each quote.',
    's.texto': 'Text', 's.pega': 'Paste your text here…', 's.analizar': 'Analyse', 's.enviar': 'Send and analyse',
    's.paso2': 'Step 2 of 2', 's.resultado.lede': 'Points marked ✓ have a literal quote verified in your text; those marked ⚠ do not: check them.',
    'f.pie': 'Support tool: the AI can make mistakes and the final decision is yours. Your data is stored only in this browser.',
    'Prueba con el ejemplo: no necesita clave.': 'Try the example: no key needed.', 'Siguiente: resultado': 'Next: result', 'Pega tu texto y pulsa «Analizar».': 'Paste your text and press “Analyse”.', 'Descarga el resultado en Word o CSV.': 'Download the result as Word or CSV.', 'Empezar': 'Start',
    '¿Qué hace?': 'What does it do?', 'Lee tu texto y propone sus puntos clave. Cada punto lleva una cita literal de tu texto.': 'It reads your text and proposes its key points. Each point carries a literal quote from your text.',
    'Citas verificadas': 'Verified quotes', 'El código comprueba que cada cita aparece de verdad en tu texto. Las que no aparecen se marcan con ⚠: revísalas.': 'The code checks that every quote really appears in your text. Those that do not are marked ⚠: check them.',
    'Privacidad': 'Privacy', 'Tu texto se guarda solo en este navegador. Al analizar, sale hacia tu proveedor de IA con los datos personales enmascarados, y antes del primer envío ves lo que sale.': 'Your text is stored only in this browser. When you analyse, it goes to your AI provider with personal data masked, and before the first send you see what goes out.',
    'Tu clave de IA': 'Your AI key', 'Funciona con OpenAI, Google Gemini o Anthropic Claude. La clave se guarda solo en este navegador.': 'It works with OpenAI, Google Gemini or Anthropic Claude. The key is stored only in this browser.',
    'Ejemplo de demostración, sin usar la IA': 'Demonstration example, without using the AI', 'Escribe al menos unas 40 palabras': 'Write at least about 40 words', 'Analizando…': 'Analysing…',
    'Se enviarán unos {0} caracteres a {1}. Se han enmascarado {2} dato(s) personales.': 'About {0} characters will be sent to {1}. {2} personal data item(s) have been masked.',
    'Tienes un análisis guardado en este navegador.': 'You have an analysis saved in this browser.', 'Verlo': 'View it',
    'Aún no hay resultado. Analiza un texto en el paso anterior.': 'There is no result yet. Analyse a text in the previous step.', 'Aún no hay resultado': 'There is no result yet',
    'Resumen': 'Summary', 'Puntos clave': 'Key points', '{0} de {1} con cita verificada': '{0} of {1} with a verified quote', 'La IA no aportó una cita que aparezca en tu texto.': 'The AI did not provide a quote that appears in your text.',
    'Cifras que no están en tu texto: {0}.': 'Figures that are not in your text: {0}.', '[sin cita verificada] ': '[no verified quote] ',
    'Generado con {0}. La IA propone; la verificación de las citas la hace el código.': 'Generated with {0}. The AI proposes; the code verifies the quotes.', 'punto': 'point', 'cita': 'quote', 'cita_verificada': 'quote_verified', 'sí': 'yes', 'no': 'no'
  },
  pt: {
    'title': {{TITLE_PT}},
    'hero.eyebrow': {{EYEBROW_PT}}, 'hero.h1': {{H1_PT}}, 'hero.lede': {{LEDE_PT}},
    's.empezar': 'Começar', 's.ejemplo': 'Ver um exemplo', 'Descargar': 'Descarregar', 'Material': 'Material', 'Resultado': 'Resultado',
    's.j1b': 'Fornece o material', 's.j1s': 'Escreve ou carrega o que quer analisar.', 's.j2b': 'A IA propõe', 's.j2s': 'Cada afirmação é verificada por código face ao seu material.', 's.j3b': 'Decide e descarrega', 's.j3s': 'Revê o resultado e exporta-o.',
    's.zl': '<li>O seu material e os seus resultados, guardados neste navegador</li><li>A sua chave de IA</li><li>As verificações e os descarregamentos</li>',
    's.zn': '<li>O texto que decidir analisar, com os dados pessoais mascarados</li><li>Antes do primeiro envio vê o que sai</li>',
    's.paso1': 'Passo 1 de 2', 's.material': 'O seu material', 's.material.lede': 'Escreva ou cole o texto. A IA proporá os pontos-chave com uma citação literal do seu texto, e o código verificará cada citação.',
    's.texto': 'Texto', 's.pega': 'Cole aqui o seu texto…', 's.analizar': 'Analisar', 's.enviar': 'Enviar e analisar',
    's.paso2': 'Passo 2 de 2', 's.resultado.lede': 'Os pontos com ✓ têm uma citação literal verificada no seu texto; os marcados com ⚠ não a têm: reveja-os.',
    'f.pie': 'Ferramenta de apoio: a IA pode enganar-se e a decisão final é sua. Os seus dados são guardados apenas neste navegador.',
    'Prueba con el ejemplo: no necesita clave.': 'Experimente o exemplo: não precisa de chave.', 'Siguiente: resultado': 'Seguinte: resultado', 'Pega tu texto y pulsa «Analizar».': 'Cole o seu texto e prima «Analisar».', 'Descarga el resultado en Word o CSV.': 'Descarregue o resultado em Word ou CSV.', 'Empezar': 'Começar',
    '¿Qué hace?': 'O que faz?', 'Lee tu texto y propone sus puntos clave. Cada punto lleva una cita literal de tu texto.': 'Lê o seu texto e propõe os seus pontos-chave. Cada ponto traz uma citação literal do seu texto.',
    'Citas verificadas': 'Citações verificadas', 'El código comprueba que cada cita aparece de verdad en tu texto. Las que no aparecen se marcan con ⚠: revísalas.': 'O código verifica que cada citação aparece mesmo no seu texto. As que não aparecem são marcadas com ⚠: reveja-as.',
    'Privacidad': 'Privacidade', 'Tu texto se guarda solo en este navegador. Al analizar, sale hacia tu proveedor de IA con los datos personales enmascarados, y antes del primer envío ves lo que sale.': 'O seu texto é guardado apenas neste navegador. Ao analisar, segue para o seu fornecedor de IA com os dados pessoais mascarados, e antes do primeiro envio vê o que sai.',
    'Tu clave de IA': 'A sua chave de IA', 'Funciona con OpenAI, Google Gemini o Anthropic Claude. La clave se guarda solo en este navegador.': 'Funciona com OpenAI, Google Gemini ou Anthropic Claude. A chave é guardada apenas neste navegador.',
    'Ejemplo de demostración, sin usar la IA': 'Exemplo de demonstração, sem usar a IA', 'Escribe al menos unas 40 palabras': 'Escreva pelo menos umas 40 palavras', 'Analizando…': 'A analisar…',
    'Se enviarán unos {0} caracteres a {1}. Se han enmascarado {2} dato(s) personales.': 'Serão enviados cerca de {0} caracteres para {1}. Foram mascarados {2} dado(s) pessoais.',
    'Tienes un análisis guardado en este navegador.': 'Tem uma análise guardada neste navegador.', 'Verlo': 'Ver',
    'Aún no hay resultado. Analiza un texto en el paso anterior.': 'Ainda não há resultado. Analise um texto no passo anterior.', 'Aún no hay resultado': 'Ainda não há resultado',
    'Resumen': 'Resumo', 'Puntos clave': 'Pontos-chave', '{0} de {1} con cita verificada': '{0} de {1} com citação verificada', 'La IA no aportó una cita que aparezca en tu texto.': 'A IA não apresentou uma citação que apareça no seu texto.',
    'Cifras que no están en tu texto: {0}.': 'Números que não estão no seu texto: {0}.', '[sin cita verificada] ': '[sem citação verificada] ',
    'Generado con {0}. La IA propone; la verificación de las citas la hace el código.': 'Gerado com {0}. A IA propõe; a verificação das citações é feita pelo código.', 'punto': 'ponto', 'cita': 'citação', 'cita_verificada': 'citação_verificada', 'sí': 'sim', 'no': 'não'
  }
};
