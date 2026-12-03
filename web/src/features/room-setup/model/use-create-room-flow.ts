import type { FormEvent } from 'react';
import { useRef, useState } from 'react';

import type { CreateRoomRequest } from '../../../entities/room';
import { isRoomNameValid } from '../../../entities/room';
import { ApiError, apiMessage } from '../../../shared/api';
import { useTelegramBack } from '../../../shared/platform';
import type { CreateRoomFlowOptions } from './types';

export function useCreateRoomFlow({
  initialDraft,
  initialStep = 1,
  initialInvitation,
  createRoom,
  onExit,
}: CreateRoomFlowOptions) {
  const [draft, setDraft] = useState(initialDraft);
  const [step, setStep] = useState<1 | 2 | 3>(initialInvitation ? 3 : initialStep);
  const [invitation, setInvitation] = useState(initialInvitation);
  const [error, setError] = useState('');
  const [canFixError, setCanFixError] = useState(false);
  const [pending, setPending] = useState(false);
  const busy = useRef(false);

  function back() {
    if (busy.current) {
      return;
    }
    if (step === 2) {
      setError('');
      setStep(1);
    } else {
      onExit();
    }
  }
  useTelegramBack(back);

  function goToRules(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isRoomNameValid(draft.name)) {
      setStep(2);
    }
  }

  async function submitRoom(settings: CreateRoomRequest['settings']) {
    if (busy.current) {
      return;
    }
    busy.current = true;
    setPending(true);
    setError('');
    try {
      const result = await createRoom({
        name: draft.name.trim(),
        participates: draft.participates,
        settings,
      });
      if (!result) {
        return;
      }
      setInvitation(result);
      setStep(3);
    } catch (error) {
      const invalid = error instanceof ApiError && error.status === 422;
      setCanFixError(invalid);
      setError(
        invalid
          ? 'Проверь название, бюджет и дату обмена.'
          : apiMessage(error, 'Не удалось завершить создание комнаты. Попробуй ещё раз.'),
      );
    } finally {
      busy.current = false;
      setPending(false);
    }
  }

  return {
    draft,
    setDraft,
    step,
    invitation,
    error,
    setError,
    canFixError,
    pending,
    back,
    goToRules,
    submitRoom,
  };
}
