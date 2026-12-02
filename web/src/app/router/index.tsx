import { createBrowserRouter, redirectDocument } from 'react-router';
import { HomePage } from '../../pages/home';
import { telegramInitData } from '../../shared/platform';
import { SessionLayout } from './session';

const preview = import.meta.env.DEV && !telegramInitData();

export const router = createBrowserRouter(preview ? [
  { path: '/', element: <HomePage /> },
  { path: '/rooms', loader: () => redirectDocument('/dev/rooms.html') },
  { path: '/rooms/new', loader: () => redirectDocument('/dev/create-room.html') },
  { path: '/rooms/join', loader: () => redirectDocument('/dev/join.html') },
  { path: '/rooms/:id', loader: ({ params }) => redirectDocument('/dev/room.html?id=' + encodeURIComponent(params.id ?? '')) },
] : [{
  element: <SessionLayout />,
  children: [
    { path: '/', element: <HomePage /> },
    { path: '/rooms', lazy: async () => ({ Component: (await import('./entry')).RoomsRoute }) },
    { path: '/rooms/new', lazy: async () => ({ Component: (await import('./entry')).CreateRoute }) },
    { path: '/rooms/join', lazy: async () => ({ Component: (await import('./entry')).JoinRoute }) },
    { path: '/rooms/:id', lazy: async () => ({ Component: (await import('./room-route')).RoomRoute }) },
    { path: '*', element: <HomePage /> },
  ],
}]);
