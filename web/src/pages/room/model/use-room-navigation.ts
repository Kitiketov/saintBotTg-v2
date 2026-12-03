import { useNavigate, useSearchParams } from 'react-router';

import type { RoomNavigationOptions, RoomView } from './types';

export function useRoomNavigation({ room, reset }: RoomNavigationOptions) {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const caps = room?.capabilities;
  const canInvite = caps?.rotate_invitation || caps?.revoke_invitation;
  const screen = params.get('screen');
  let view: RoomView = 'main';
  if (screen === 'wishlist' && caps?.edit_wishlist) {
    view = 'wishlist';
  }
  if (screen === 'members' || screen === 'admins') {
    view = 'members';
  }
  if (screen === 'settings' && caps?.edit_settings) {
    view = 'settings';
  }
  if (screen === 'invitation' && canInvite) {
    view = 'invitation';
  }
  if (screen === 'draw' && caps?.reveal_recipient) {
    view = 'draw';
  }
  if (screen === 'recipient' && room?.assignment?.revealed) {
    view = 'recipient';
  }

  function show(next: RoomView, replace = false) {
    reset();
    setParams(next === 'main' ? {} : { screen: next }, { replace });
    window.scrollTo(0, 0);
  }
  function clearGiftLink() {
    if (params.has('gift')) {
      setParams({ screen: 'wishlist' }, { replace: true });
    }
  }
  return {
    view,
    canInvite,
    show,
    navigate,
    clearGiftLink,
    giftLink: view === 'wishlist' && params.has('gift'),
  };
}
