import { useState } from 'react';
import { createRoot } from 'react-dom/client';
import '../src/app/layouts/base.css';
import type { components } from '../src/shared/api';
import '../src/shared/styles/fonts.css';
import '../src/shared/styles/tokens.css';
import { JoinCodeScreen, JoinConfirmationScreen, JoinWishesScreen } from '../src/widgets/join-room';
import {
  demoCommentKey,
  demoInvitationCodeLength,
  demoJoinCode,
  getDemoInvitation,
  getDemoRoomStatus,
  getDemoSettings,
  joinDemoRoom,
  listDemoRooms,
} from './room-data';

const params = new URLSearchParams(location.search);
const linkedRoom = params.get('room');
const exampleCode = params.get('code')?.trim().toUpperCase() || demoJoinCode;
const samplePreview: components['schemas']['InvitationPreview'] = {
  name: params.has('long') ? 'СамаяДлиннаяКомнатаДляПроверкиПереноса' : 'Друзья_2027',
  can_join: !params.has('closed'),
  settings: {
    budget_min: 500,
    budget_max: 1500,
    currency: 'RUB',
    exchange_date: '2027-12-31',
    exchange_type: 'together',
  },
};

function findInvitation(code: string) {
  return listDemoRooms().find(
    ({ room }) =>
      (!linkedRoom || room.id === linkedRoom) && getDemoInvitation(room.id)?.code === code,
  );
}

function JoinDemo() {
  const [code, setCode] = useState(exampleCode);
  const [step, setStep] = useState(params.has('wishes') ? 3 : params.has('preview') ? 2 : 1);
  const [comment, setComment] = useState('');
  const [target, setTarget] = useState<ReturnType<typeof findInvitation>>();
  const [error, setError] = useState<string>();
  const preview = target
    ? {
        name: target.room.name,
        settings: target.room.settings,
        ...getDemoSettings(target.room.id),
        can_join: getDemoRoomStatus(target.room) === 'registration',
      }
    : samplePreview;

  function finish(gift = false) {
    if (target && findInvitation(code)?.room.id !== target.room.id) {
      setStep(1);
      setError('Приглашение не найдено');
      return;
    }
    const id = joinDemoRoom(preview.name, target?.room.id);
    if (comment.trim()) {
      sessionStorage.setItem(demoCommentKey(id), comment.trim());
    }
    const roomUrl = new URL('/dev/room.html', location.origin);
    roomUrl.searchParams.set('id', id);
    if (gift) {
      roomUrl.searchParams.set('gift', '');
    }
    location.assign(roomUrl.href);
  }

  if (step === 3) {
    return (
      <JoinWishesScreen
        roomName={params.has('wishes') ? 'Друзья 2027' : preview.name}
        comment={comment}
        onCommentChange={setComment}
        onBack={() => setStep(2)}
        onSave={() => finish()}
        onSkip={() => finish()}
        onAddGift={() => finish(true)}
      />
    );
  }

  if (step === 2) {
    return (
      <JoinConfirmationScreen
        invitation={preview}
        displayName="Александр"
        onBack={() => setStep(1)}
        onSubmit={() => setStep(3)}
      />
    );
  }

  return (
    <JoinCodeScreen
      code={code}
      codeLength={demoInvitationCodeLength}
      error={error}
      onCodeChange={(value) => {
        setError(undefined);
        setCode(value);
      }}
      onBack={() => location.assign('/')}
      onSubmit={(value) => {
        const found = findInvitation(value);
        if (found || (!linkedRoom && !params.has('code') && value === demoJoinCode)) {
          setCode(value);
          setTarget(found);
          setStep(2);
        } else {
          setError('Приглашение не найдено');
        }
      }}
    />
  );
}

const root = document.getElementById('join-preview');
if (root) {
  createRoot(root).render(<JoinDemo />);
}
