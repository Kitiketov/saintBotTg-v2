import { createBrowserRouter, redirectDocument } from 'react-router';
import type { LoaderFunctionArgs } from 'react-router';

import { HomePage } from '../../pages/home';

export const router = createBrowserRouter([
  { path: '/', element: <HomePage /> },
  ...(import.meta.env.DEV ? [
    { path: '/rooms', loader: () => redirectDocument('/dev/rooms.html') },
    { path: '/rooms/new', loader: () => redirectDocument('/dev/create-room.html') },
    { path: '/rooms/join', loader: () => redirectDocument('/dev/join.html') },
    {
      path: '/rooms/:id',
      loader: ({ params }: LoaderFunctionArgs) => redirectDocument('/dev/room.html?id=' + encodeURIComponent(params.id ?? '')),
    },
  ] : []),
]);
