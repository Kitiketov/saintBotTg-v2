import { useEffect, useId, useRef, useState } from 'react';

import { dialogTrigger } from '../../../../shared/ui';
import styles from './gift-card.module.css';
import type { GiftCardProps } from './model/types';

export function GiftCard({ item, onEdit }: GiftCardProps) {
  const [expanded, setExpanded] = useState(false);
  const [clipped, setClipped] = useState(false);
  const detailsId = useId();
  const titleRef = useRef<HTMLHeadingElement>(null);
  const commentRef = useRef<HTMLParagraphElement>(null);
  const { title, comment, media, url } = item;
  const cover = media[0];
  const canExpand = Boolean(cover || clipped || expanded);
  const link = url && /^https?:\/\//i.test(url) ? url : undefined;

  useEffect(() => {
    if (expanded || cover) {
      return;
    }

    const elements = [titleRef.current, commentRef.current].filter((element) => element !== null);
    const check = () =>
      setClipped(elements.some((element) => element.scrollHeight - element.clientHeight > 1));
    const observer = new ResizeObserver(check);
    elements.forEach((element) => observer.observe(element));
    check();
    return () => observer.disconnect();
  }, [title, comment, cover, expanded]);

  return (
    <article className={styles.item} data-expanded={expanded}>
      <div className={styles.itemDetails} id={detailsId}>
        <div className={styles.itemPreview}>
          <div className={styles.itemCopy}>
            <h3 ref={titleRef}>{title}</h3>
            {comment && <p ref={commentRef}>{comment}</p>}
          </div>
          {cover && !expanded && (
            <img className={styles.itemCover} src={cover.url} alt="Фото подарка" />
          )}
        </div>
        {expanded && media.length > 0 && (
          <ul className={styles.itemPhotos} aria-label="Фотографии подарка">
            {media.map((photo, index) => (
              <li key={photo.id}>
                <img src={photo.url} alt={`Фото подарка ${index + 1}`} loading="lazy" />
              </li>
            ))}
          </ul>
        )}
      </div>
      {(canExpand || link || onEdit) && (
        <div className={styles.itemActions}>
          {canExpand && (
            <button
              type="button"
              aria-expanded={expanded}
              aria-controls={detailsId}
              onClick={() => setExpanded(!expanded)}
            >
              {expanded ? 'Свернуть' : 'Подробнее'}
            </button>
          )}
          {link && (
            <a className={styles.itemLink} href={link} target="_blank" rel="noopener noreferrer">
              Открыть ссылку
            </a>
          )}
          {onEdit && (
            <button
              type="button"
              onClick={dialogTrigger(() => onEdit(item))}
              aria-haspopup="dialog"
              aria-label={`Редактировать «${title}»`}
            >
              Редактировать
            </button>
          )}
        </div>
      )}
    </article>
  );
}
