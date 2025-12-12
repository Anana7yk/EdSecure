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

async function getUploadUrl() {
  const headers = getAuthHeaders();
  const resp = await fetch('/api/v1/storage/upload-url', { method: 'POST', headers });
  if (!resp.ok) {
    const txt = await resp.text().catch(() => '');
    throw new Error('Failed to get upload URL' + (txt ? ': ' + txt : ''));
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
    status.textContent = 'Preparing upload...';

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
      const { upload_url, file_id } = await getUploadUrl();
      status.textContent = 'Uploading file...';
      await putFileToUrl(upload_url, file);
      status.textContent = 'Creating video record...';
      // create video metadata; backend expects path as the object name in MinIO
      const video = await createVideoMeta(title, file_id);
      status.textContent = 'Video created';

      // grant permission if requested
      if (grantUser) {
        status.textContent = 'Granting permission...';
        await grantPermission(video.id, grantUser, can_view, can_download);
        status.textContent = 'Permission granted';
      }

      status.textContent = 'Upload finished successfully';
      // optionally reload to show new video
      setTimeout(() => window.location.reload(), 800);
    } catch (err) {
      console.error(err);
      status.style.color = 'darkred';
      status.textContent = 'Error: ' + err.message;
    }
  });
});
