"""Small same-origin OpenAPI viewer for B04; it needs no runtime CDN."""

DOCS_HTML = """<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>VietTrust B04 API</title>
  <link rel="stylesheet" href="/docs/style.css">
</head>
<body>
  <main>
    <h1>VietTrust B04 API</h1>
    <p>Tài liệu OpenAPI cho API M1 local. <a href="/openapi.json">Xem schema JSON</a>.</p>
    <section aria-labelledby="routes-title"><h2 id="routes-title">Endpoint</h2><div id="routes"></div></section>
    <section aria-labelledby="try-title">
      <h2 id="try-title">Thử POST /api/v1/analyze</h2>
      <label for="review">Review tự viết</label>
      <textarea id="review" maxlength="3000">Pin dùng ổn, giao hàng nhanh.</textarea>
      <button id="send" type="button">Gửi yêu cầu</button>
      <pre id="result" aria-live="polite"></pre>
    </section>
  </main>
  <script src="/docs/app.js" defer></script>
</body>
</html>
"""

DOCS_CSS = """body{font-family:system-ui,sans-serif;margin:0;color:#172033;background:#f5f7fb}
main{max-width:850px;margin:auto;padding:2rem}section{background:white;padding:1rem;margin:1rem 0;border-radius:.5rem}
code,pre{font-family:ui-monospace,monospace}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef2f8;padding:1rem}
textarea{box-sizing:border-box;display:block;width:100%;min-height:7rem;margin:.5rem 0;padding:.75rem}
button{padding:.6rem 1rem}a{color:#0645ad}.route{border-top:1px solid #d7deea;padding:.5rem 0}
"""

DOCS_JS = """'use strict';
const routes = document.getElementById('routes');
const result = document.getElementById('result');
fetch('/openapi.json').then(r => r.json()).then(spec => {
  Object.entries(spec.paths).forEach(([path, operations]) => {
    Object.entries(operations).forEach(([method, operation]) => {
      const row = document.createElement('div');
      row.className = 'route';
      const code = document.createElement('code');
      code.textContent = method.toUpperCase() + ' ' + path;
      const description = document.createElement('span');
      description.textContent = ' — ' + (operation.summary || '');
      row.append(code, description);
      routes.append(row);
    });
  });
}).catch(() => { routes.textContent = 'Không thể tải schema OpenAPI.'; });
document.getElementById('send').addEventListener('click', async () => {
  result.textContent = 'Đang gửi…';
  try {
    const response = await fetch('/api/v1/analyze', {
      method: 'POST', headers: {'Content-Type': 'application/json; charset=utf-8'},
      body: JSON.stringify({review_text: document.getElementById('review').value})
    });
    const data = await response.json();
    result.textContent = JSON.stringify(data, null, 2);
  } catch (_) { result.textContent = 'Không thể gửi yêu cầu.'; }
});
"""
