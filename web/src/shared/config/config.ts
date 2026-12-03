const configuredMediaLimit = Number(import.meta.env.VITE_MEDIA_MAX_BYTES);

export const config = {
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL || '',
  mediaMaxBytes:
    Number.isSafeInteger(configuredMediaLimit) && configuredMediaLimit >= 1024
      ? configuredMediaLimit
      : 8 * 1024 * 1024,
};
