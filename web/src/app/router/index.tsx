import { createBrowserRouter, redirectDocument } from 'react-router';

import { HomePage } from '../../pages/home';

export const router = createBrowserRouter([
  { path: '/', element: <HomePage /> },
  ...(import.meta.env.DEV ? [
    { path: '/rooms/new', loader: () => redirectDocument('/dev/create-room.html') },
  ] : []),
]);
