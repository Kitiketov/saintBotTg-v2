import { api, apiData } from '../../../shared/api';

export function drawRoom(id: string) {
  const params = { path: { room_id: id } };
  return apiData(api.POST('/api/v1/rooms/{room_id}/draw', { params }));
}

export function completeRoom(id: string) {
  const params = { path: { room_id: id } };
  return apiData(api.POST('/api/v1/rooms/{room_id}/complete', { params }));
}

export function patchParticipation(id: string, participates: boolean) {
  const params = { path: { room_id: id } };
  return apiData(
    api.PATCH('/api/v1/rooms/{room_id}/participation', { params, body: { participates } }),
  );
}

export function revealRecipient(id: string) {
  const params = { path: { room_id: id } };
  return apiData(api.POST('/api/v1/rooms/{room_id}/assignment/reveal', { params }));
}

export function updateGiftReady(id: string, ready: boolean) {
  const params = { path: { room_id: id } };
  return apiData(
    api.PUT('/api/v1/rooms/{room_id}/assignment/gift-ready', { params, body: { ready } }),
  );
}

export function queueReminder(id: string) {
  const params = { path: { room_id: id } };
  return apiData(api.POST('/api/v1/rooms/{room_id}/reminders', { params }));
}
