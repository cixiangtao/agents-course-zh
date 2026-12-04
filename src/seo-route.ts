import { defineRouteMiddleware } from '@astrojs/starlight/route-data';

export const onRequest = defineRouteMiddleware(({ locals }) => {
  const route = locals.starlightRoute;
  if (route.id !== '404') return;

  route.head = route.head.filter(({ attrs }) =>
    attrs?.rel !== 'canonical' &&
    !String(attrs?.property ?? '').startsWith('og:') &&
    !String(attrs?.name ?? '').startsWith('twitter:')
  );
  route.head.push({ tag: 'meta', attrs: { name: 'robots', content: 'noindex' } });
});
