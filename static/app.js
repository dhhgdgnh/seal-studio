const form = document.querySelector('#form');
const status = document.querySelector('#status');
let previewUrl, thumbUrl;
function message(text, error = false) { status.textContent = text; status.classList.toggle('error', error); }
function invalidate() { document.querySelector('#preview-image').hidden = true; document.querySelector('#empty').hidden = false; message('设置已更新，请刷新预览查看效果。'); }
for (const name of ['pdf', 'seal']) {
  const input = form.elements[name];
  const zone = document.querySelector(`#${name}-zone`);
  input.addEventListener('change', () => {
    document.querySelector(`#${name}-name`).textContent = input.files[0]?.name || (name === 'pdf' ? '选择或拖入 PDF 文档' : '上传印章图片');
    if (name === 'pdf') { document.querySelector('#page').value = 1; document.querySelector('#page').removeAttribute('max'); document.querySelector('#page-count').textContent = '—'; }
    if (name === 'seal') {
      if (thumbUrl) URL.revokeObjectURL(thumbUrl);
      const img = document.querySelector('#seal-thumb');
      img.hidden = !input.files.length;
      if (input.files.length) img.src = thumbUrl = URL.createObjectURL(input.files[0]);
    }
    invalidate();
  });
  for (const event of ['dragover', 'dragleave', 'drop']) zone.addEventListener(event, () => zone.classList.toggle('drag', event === 'dragover'));
}
for (const name of ['position', 'opacity']) form.elements[name].addEventListener('input', () => { document.querySelector(`#${name}-value`).value = form.elements[name].value + '%'; invalidate(); });
for (const name of ['width', 'side', 'remove_white']) form.elements[name].addEventListener('change', invalidate);
async function run(preview) {
  if (!form.reportValidity()) return;
  const page = document.querySelector('#page');
  if (preview && !page.reportValidity()) return;
  const data = new FormData(form);
  data.set('remove_white', String(form.elements.remove_white.checked));
  data.set('page', page.value);
  const buttons = [document.querySelector('#preview-button'), document.querySelector('#download')];
  buttons.forEach(button => button.disabled = true);
  message(preview ? '正在生成预览，请稍候…' : '正在逐页盖章并生成 PDF，请稍候…');
  try {
    const response = await fetch(`/api/${preview ? 'preview' : 'stamp'}`, { method: 'POST', body: data });
    if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(body.error || '服务器暂时无法处理，请稍后重试'); }
    const blob = await response.blob();
    if (preview) {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(blob);
      const img = document.querySelector('#preview-image'); img.src = previewUrl; img.hidden = false;
      document.querySelector('#empty').hidden = true;
      const count = response.headers.get('X-Page-Count');
      page.max = count; document.querySelector('#page-count').textContent = count;
      message(`共 ${count} 页，印章已等分为 ${count} 份。当前为第 ${page.value} 页预览。`);
    } else {
      const url = URL.createObjectURL(blob), link = document.createElement('a');
      link.href = url; link.download = form.elements.pdf.files[0].name.replace(/\.pdf$/i, '') + '_骑缝章.pdf';
      document.body.append(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 30000);
      message('盖章完成，PDF 已开始下载。');
    }
  } catch (error) { message(error.message || '连接失败，请检查网络', true); }
  finally { buttons.forEach(button => button.disabled = false); }
}
form.addEventListener('submit', event => { event.preventDefault(); run(false); });
document.querySelector('#preview-button').addEventListener('click', () => run(true));
document.querySelector('#page').addEventListener('change', () => run(true));
