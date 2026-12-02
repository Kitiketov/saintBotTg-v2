import { useState } from 'react';
import { createRoot } from 'react-dom/client';

import { JoinCodeScreen, JoinConfirmationScreen, JoinWishesScreen } from '../src/pages/join';
import type { components } from '../src/shared/api';
import '../src/shared/ui/fonts.css';
import '../src/shared/ui/tokens.css';
import '../src/app/layouts/base.css';


const params = new URLSearchParams(location.search);
const exampleCode = params.get('code') || 'Друзья_2027:1234';
const preview: components['schemas']['InvitationPreview'] = {
  name: params.has('long')
    ? 'СамаяДлиннаяКомнатаДляПроверкиПереноса'
    : params.get('code') || 'Друзья_2027',
  can_join: !params.has('closed'),
  settings: {
    budget_min: 500,
    budget_max: 1500,
    currency: 'RUB',
    exchange_date: '2027-12-31',
    exchange_type: 'together',
  },
};

function JoinDemo() {
  const [code, setCode] = useState(exampleCode);
  const [step, setStep] = useState(params.has('wishes') ? 3 : params.has('preview') ? 2 : 1);
  const [comment, setComment] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState<string>();

  if (message) return <output>{message}</output>;

  if (step === 3) {
    return (
      <JoinWishesScreen
        roomName={params.has('wishes') ? 'Друзья 2027' : preview.name}
        comment={comment}
        onCommentChange={setComment}
        onBack={() => setStep(2)}
        onSave={(payload) => setMessage(payload.comment ?? 'Пожелания сохранены')}
        onSkip={() => setMessage('Пожелания пропущены')}
        onAddGift={() => setMessage('Запрошен редактор подарка')}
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
      error={error}
      onCodeChange={(value) => {
        setError(undefined);
        setCode(value);
      }}
      onBack={() => location.assign('/')}
      onSubmit={(value) => {
        if (value === exampleCode) setStep(2);
        else setError('Приглашение не найдено');
      }}
    />
  );
}

const root = document.getElementById('join-preview');
if (root) createRoot(root).render(<JoinDemo />);
