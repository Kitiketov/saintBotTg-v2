import { createRoot } from 'react-dom/client';

import { ActionButton, CountdownBanner, CountdownDigit, Field, TextArea } from '../src/shared/ui';
import type { ActionVariant } from '../src/shared/ui';

import '../src/shared/ui/fonts.css';
import '../src/shared/ui/tokens.css';
import './ui.css';

const actions: Record<ActionVariant, string> = {
  homePrimary: 'СОЗДАТЬ КОМНАТУ',
  homeSecondary: 'ПРИСОЕДИНИТЬСЯ',
  primary: 'Далее',
  share: 'Поделиться приглашением',
  shareCompact: 'Поделиться приглашением',
  copy: 'Скопировать код',
  text: 'Пропустить',
  addGift: 'Добавить подарок',
  dangerOutline: 'Удалить участника',
};

function Catalog() {
  return (
    <>
      <h1>Компоненты Kotanta</h1>
      <section id="countdown" aria-labelledby="countdown-title">
        <h2 id="countdown-title">До Нового года</h2>
        <div className="countdown-example">
          <CountdownBanner days={100} />
        </div>
        <ul className="digit-examples" aria-label="Авторские цифры">
          {Array.from({ length: 10 }, (_, digit) => (
            <li key={digit}>
              <figure>
                <CountdownDigit digit={digit} />
                <figcaption>{digit}</figcaption>
              </figure>
            </li>
          ))}
        </ul>
      </section>
      <section>
        <h2>Кнопки</h2>
        {(Object.entries(actions) as [ActionVariant, string][]).map(([variant, label]) => (
          <div className="examples" key={variant}>
            <ActionButton variant={variant}>{label}</ActionButton>
            <ActionButton variant={variant} disabled>{label}</ActionButton>
          </div>
        ))}
      </section>
      <section>
        <h2>Поля</h2>
        <label>Текст <Field defaultValue="Друзья_2027" /></label>
        <label>Сумма <Field variant="amount" inputMode="decimal" placeholder="от 500 ₽" /></label>
        <label>Дата <Field variant="date" defaultValue="2027-12-31" /></label>
        <label>Комментарий <TextArea placeholder="Напиши пожелание…" /></label>
        <label>Недоступное поле <Field defaultValue="Друзья_2027" disabled /></label>
      </section>
      <section>
        <h2>Авторская кириллица</h2>
        <p className="display">АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ</p>
      </section>
    </>
  );
}

const root = document.getElementById('catalog');
if (root) createRoot(root).render(<Catalog />);
