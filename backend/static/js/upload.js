// Upload flow:
// 1) Request presigned upload URL from backend (/api/v1/storage/upload-url)
// 2) PUT file directly to MinIO using the presigned URL
// 3) Create Video metadata via POST /api/v1/videos/
// 4) Optionally grant permissions via POST /api/v1/video_permissions/{video_id}/permissions

function getAuthHeaders() {
  const token = localStorage.getItem('access_token');
  if (token) {
    return { Authorization: 'Bearer ' + token };
  }
  return {};
}

function getAuthHeaders() {
  // Сначала — значение из поля формы (если она на странице)
  const tokenInput = document.getElementById('token');
  let token = null;
  if (tokenInput && tokenInput.value && tokenInput.value.trim()) {
    token = tokenInput.value.trim();
  } else {
    // fallback — localStorage
    token = localStorage.getItem('access_token');
  }

  if (token) {
    return { Authorization: 'Bearer ' + token };
  }
  return {};
}

async function getUploadUrl(videoId) {
  const headers = getAuthHeaders();
  const resp = await fetch(`/api/v1/storage/upload-url?video_id=${videoId}`, {
    method: 'POST',
    headers
  });
  if (!resp.ok) {
    const txt = await resp.text().catch(() => '');
    throw new Error('Failed to get upload URL: ' + txt);
  }
  return resp.json();
}

async function putFileToUrl(url, file) {
  const resp = await fetch(url, { method: 'PUT', body: file });
  if (!resp.ok) {
    const txt = await resp.text().catch(() => '');
    throw new Error('Upload failed' + (txt ? ': ' + txt : ''));
  }
}

async function createVideoMeta(title, path) {
  const body = { title, path };
  const headers = Object.assign({ 'Content-Type': 'application/json' }, getAuthHeaders());
  if (!headers.Authorization) throw new Error('Missing access token. Please authenticate first (store token in localStorage.access_token).');
  const resp = await fetch('/api/v1/videos/', {
    method: 'POST',
    headers,
    body: JSON.stringify(body),
  });
  if (!resp.ok) {
    const txt = await resp.text().catch(() => '');
    throw new Error('Failed to create video metadata' + (txt ? ': ' + txt : ''));
  }
  return resp.json();
}

async function grantPermission(videoId, userId, can_view, can_download) {
  const body = {
    user_id: userId,
    video_id: videoId,
    can_view: can_view,
    can_download: can_download,
  };
  const headers = Object.assign({ 'Content-Type': 'application/json' }, getAuthHeaders());
  if (!headers.Authorization) throw new Error('Missing access token. Please authenticate first (store token in localStorage.access_token).');
  const resp = await fetch(`/api/v1/video_permissions/${videoId}/permissions`, {
    method: 'POST',
    headers,
    body: JSON.stringify(body),
  });
  if (!resp.ok) {
    const txt = await resp.text().catch(() => '');
    throw new Error('Failed to grant permission' + (txt ? ': ' + txt : ''));
  }
  return resp.json();
}

document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('videoUploadForm');
  const status = document.getElementById('uploadStatus');

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    status.textContent = 'Creating record in database...';

    const title = document.getElementById('title').value.trim();
    const fileInput = document.getElementById('file');
    const grantUser = document.getElementById('grant_user').value.trim();
    const can_view = document.getElementById('can_view').checked;
    const can_download = document.getElementById('can_download').checked;

    if (!fileInput.files.length) {
      status.textContent = 'Please select a file';
      return;
    }
    const file = fileInput.files[0];

try {
      // ШАГ 1: Создаем запись в БД (статус будет pending)
      // В поле path пока можно передать что угодно, сервис его перезапишет
      const video = await createVideoMeta(title, "temporary_path");
      const videoId = video.id;

      // ШАГ 2: Получаем URL для загрузки, привязанный к этому ID
      status.textContent = 'Requesting upload URL...';
      const { upload_url } = await getUploadUrl(videoId);

      // ШАГ 3: Загружаем файл напрямую в MinIO
      status.textContent = 'Uploading file to MinIO...';
      await putFileToUrl(upload_url, fileInput.files[0]);

      status.textContent = 'Upload finished successfully!';
      
      // Если есть права доступа, выдаем их
      if (grantUser) {
        await grantPermission(videoId, grantUser, can_view, can_download);
      }

      status.textContent = 'Upload finished successfully';
      setTimeout(() => window.location.reload(), 800);
    } catch (err) {
      console.error(err);
      status.style.color = 'darkred';
      status.textContent = 'Error: ' + err.message;
    }
  });
});
