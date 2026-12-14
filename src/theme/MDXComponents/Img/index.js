import React, {useEffect, useRef, useState} from 'react';
import clsx from 'clsx';
import styles from './styles.module.css';

/* A phone screenshot is about twice as tall as it is wide. Long desktop
   captures (up to about 1.35 times as tall as wide) stay at full width. */
const PHONE_RATIO = 1.6;

const isPhone = (img) =>
  img.naturalWidth > 0 && img.naturalHeight >= img.naturalWidth * PHONE_RATIO;

/**
 * Images in Markdown, as the theme's own MDXComponents/Img renders them,
 * plus one change: a phone screenshot shows at phone width instead of
 * being stretched to the width of the column like the desktop ones.
 */
export default function MDXImg(props) {
  const ref = useRef(null);
  const [phone, setPhone] = useState(false);

  // An image that loaded before the page became interactive fires no onLoad.
  useEffect(() => {
    if (ref.current?.complete) setPhone(isPhone(ref.current));
  }, []);

  return (
    // eslint-disable-next-line jsx-a11y/alt-text
    <img
      decoding="async"
      loading="lazy"
      {...props}
      ref={ref}
      onLoad={(event) => {
        setPhone(isPhone(event.currentTarget));
        props.onLoad?.(event);
      }}
      className={clsx(props.className, styles.img, phone && styles.phone)}
    />
  );
}
