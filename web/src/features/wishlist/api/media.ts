import { api, apiData } from '../../../shared/api';

export function uploadPhoto(file: File, signal: AbortSignal) {
  return apiData(api.POST('/api/v1/media', {
          body: { file: file.name },
          signal,
          bodySerializer: () => {
            const form = new FormData();
            form.set('file', file);
            return form;
          },
        }));
}

export function deletePhoto(id: string, signal: AbortSignal) {
  return apiData(api.DELETE('/api/v1/media/{media_id}', { params: { path: { media_id: id } }, signal }));
}
