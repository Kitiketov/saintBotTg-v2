import type { FormEventHandler } from 'react';

export type RoomNameFormProps = {
  name: string;
  participates: boolean;
  onNameChange: (name: string) => void;
  onParticipationChange: (participates: boolean) => void;
  onSubmit: FormEventHandler<HTMLFormElement>;
};
