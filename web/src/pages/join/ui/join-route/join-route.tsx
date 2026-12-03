import { useLocation, useOutletContext } from 'react-router';

import type { User } from '../../../../entities/user';
import {
  JoinCodeScreen,
  JoinConfirmationScreen,
  JoinWishesScreen,
} from '../../../../widgets/join-room';
import { useJoinFlow } from '../../model/use-join-flow';

export function JoinRoute() {
  const { user } = useOutletContext<{ user: User }>();
  const { state } = useLocation();
  const flow = useJoinFlow(state?.code);
  const { joined, details, pending, error, back } = flow;

  if (joined) {
    return (
      <JoinWishesScreen
        roomName={joined.name}
        comment={flow.comment}
        onCommentChange={flow.setComment}
        pending={pending}
        error={error}
        onBack={back}
        onSkip={() => flow.openRoom()}
        onSave={flow.saveWishes}
        onAddGift={flow.addGift}
      />
    );
  }
  if (details) {
    return (
      <JoinConfirmationScreen
        invitation={details}
        displayName={user.display_name}
        pending={pending}
        error={error}
        onBack={back}
        onSubmit={flow.joinPreview}
      />
    );
  }
  return (
    <JoinCodeScreen
      code={flow.code}
      codeLength={8}
      pending={flow.previewing}
      error={flow.previewError}
      onBack={back}
      onCodeChange={flow.changeCode}
      onSubmit={flow.previewInvitation}
    />
  );
}
