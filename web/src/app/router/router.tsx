import { createBrowserRouter, redirectDocument } from 'react-router';

import { HomePage } from '../../pages/home';
import { telegramInitData } from '../../shared/platform';
import { SessionLayout } from './ui/session-layout/session-layout';

const preview = import.meta.env.DEV && !telegramInitData();

export const router = createBrowserRouter(
  preview
    ? [
        { path: '/', element: <HomePage /> },
        { path: '/rooms', loader: () => redirectDocument('/dev/rooms.html') },
        { path: '/rooms/new', loader: () => redirectDocument('/dev/create-room.html') },
        { path: '/rooms/join', loader: () => redirectDocument('/dev/join.html') },
        {
          path: '/rooms/:id',
          loader: ({ params }) =>
            redirectDocument('/dev/room.html?id=' + encodeURIComponent(params.id ?? '')),
        },
      ]
    : [
        {
          element: <SessionLayout />,
          children: [
            { path: '/', element: <HomePage /> },
            {
              path: '/rooms',
              lazy: async () => ({ Component: (await import('../../pages/rooms')).RoomsRoute }),
            },
            {
              path: '/rooms/new',
              lazy: async () => ({
                Component: (await import('../../pages/create-room')).CreateRoute,
              }),
            },
            {
              path: '/rooms/join',
              lazy: async () => ({ Component: (await import('../../pages/join')).JoinRoute }),
            },
            {
              path: '/rooms/:id',
              lazy: async () => ({ Component: (await import('../../pages/room')).RoomRoute }),
            },
            { path: '*', element: <HomePage /> },
          ],
        },
      ],
);
