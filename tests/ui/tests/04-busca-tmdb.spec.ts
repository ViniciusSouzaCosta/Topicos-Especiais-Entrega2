import { test, expect, Page } from '@playwright/test';
import { createUser, movieInList, openAuthenticated } from './helpers';
import searchBatman from '../fixtures/tmdb-search-batman.json';
import movie272 from '../fixtures/tmdb-movie-272.json';
import movieComedy from '../fixtures/tmdb-movie-854.json';

/**
 * Busca de filmes (RF03).
 *
 * MOCK/STUB: a API externa do TMDB é substituída por respostas fixas via
 * page.route(). Assim os testes não dependem de chave de API, de internet nem
 * do catálogo real (que muda com o tempo), e conseguimos simular falhas do TMDB.
 */
type TmdbStub = { queries: string[] };

async function stubTmdb(page: Page, options: { failWith?: number } = {}): Promise<TmdbStub> {
  const stub: TmdbStub = { queries: [] };

  await page.route('https://api.themoviedb.org/3/**', async (route) => {
    const url = new URL(route.request().url());

    if (options.failWith) {
      return route.fulfill({
        status: options.failWith,
        json: { status_code: 7, status_message: 'Invalid API key: You must be granted a valid key.' },
      });
    }
    if (url.pathname.endsWith('/search/movie')) {
      const query = url.searchParams.get('query') ?? '';
      stub.queries.push(query);
      const results = query.toLowerCase().includes('batman') ? searchBatman.results : [];
      return route.fulfill({ json: { page: 1, results, total_pages: 1, total_results: results.length } });
    }
    if (url.pathname.endsWith('/movie/272')) {
      return route.fulfill({ json: movie272 });
    }
    if (url.pathname.endsWith('/movie/854')) {
      return route.fulfill({ json: movieComedy });
    }
    return route.fulfill({ status: 404, json: { status_message: 'The resource you requested could not be found.' } });
  });

  // pôsteres: devolve uma imagem vazia em vez de ir à internet
  await page.route('https://image.tmdb.org/**', (route) =>
    route.fulfill({ status: 200, contentType: 'image/png', body: Buffer.alloc(0) }),
  );

  return stub;
}

const results = (page: Page) => page.locator('.ff-sans-cond a');

test.describe('Busca de filmes no TMDB com API mockada (RF03)', () => {
  test('UI-15 [CT10] busca por termo existente lista os filmes retornados', async ({ page, request }) => {
    const tmdb = await stubTmdb(page);
    await openAuthenticated(page, await createUser(request), '/moviesdb/list');

    await page.getByPlaceholder('Search...').fill('Batman');

    await expect(results(page)).toHaveCount(3);
    await expect(results(page).filter({ hasText: 'Batman Begins' })).toContainText('(2005');
    await expect(results(page).filter({ hasText: 'The Batman' })).toContainText('7.7 Rating');
    expect(tmdb.queries).toContain('Batman');
  });

  test('UI-16 [CT11] busca com campo vazio não exibe resultados nem erro', async ({ page, request }) => {
    const tmdb = await stubTmdb(page);
    await openAuthenticated(page, await createUser(request), '/moviesdb/list');
    const search = page.getByPlaceholder('Search...');

    await search.fill('Batman');
    await expect(results(page)).toHaveCount(3);
    await search.fill('');

    await expect(results(page)).toHaveCount(0);
    await expect(page.getByText(/Status -/)).toHaveCount(0);
    await expect(search).toBeVisible();
    expect(tmdb.queries.at(-1)).toBe('');
  });

  test('UI-17 [CT12] termo inexistente mostra lista vazia sem erro', async ({ page, request }) => {
    await stubTmdb(page);
    await openAuthenticated(page, await createUser(request), '/moviesdb/list');

    await page.getByPlaceholder('Search...').fill('xyzfilmeinexistente123');

    await expect(page).toHaveURL(/search=xyzfilmeinexistente123/);
    await expect(results(page)).toHaveCount(0);
    await expect(page.getByText(/Status -/)).toHaveCount(0);
  });

  test('UI-18 [CT13] termo com mais de 100 caracteres é enviado e a tela continua utilizável', async ({ page, request }) => {
    const tmdb = await stubTmdb(page);
    await openAuthenticated(page, await createUser(request), '/moviesdb/list');
    const longTerm = 'a'.repeat(101);

    await page.getByPlaceholder('Search...').fill(longTerm);

    await expect(page.getByPlaceholder('Search...')).toHaveValue(longTerm);
    await expect.poll(() => tmdb.queries.at(-1)).toBe(longTerm);
    await expect(results(page)).toHaveCount(0);
    await expect(page.getByText(/Status -/)).toHaveCount(0);
  });

  test('UI-19 [CT10/CT14] filme do TMDB pode ser adicionado aos favoritos', async ({ page, request }) => {
    await stubTmdb(page);
    const user = await createUser(request);
    await openAuthenticated(page, user, '/moviesdb/list');

    await page.getByPlaceholder('Search...').fill('Batman');
    await results(page).filter({ hasText: 'Batman Begins' }).click();
    await expect(page.getByRole('heading', { name: 'Batman Begins' })).toBeVisible();
    await page.getByRole('link', { name: 'Add this movie to favorite' }).click();

    await expect(page.getByPlaceholder('Title')).toHaveValue('Batman Begins');
    await expect(page.getByPlaceholder('Description')).toHaveValue(movie272.overview);
    await page.locator('select[name="genre"]').selectOption('action');
    await page.getByRole('button', { name: 'Add' }).click();

    // após salvar, o app volta para a ficha do filme no TMDB
    await expect(page).toHaveURL(/\/moviesdb\/list\/272/);
    await page.goto('/movies/list');
    await expect(movieInList(page, 'Batman Begins')).toBeVisible();
  });

  test('UI-20 [RF03] gênero do filme do TMDB (Comedy) vem preenchido ao adicionar', { tag: ['@falha-esperada', '@BUG-005'] }, async ({ page, request }) => {
    test.fail(true, 'BUG-005: o gênero não é repassado ao formulário; o campo cai sempre em "action"');
    await stubTmdb(page);
    await openAuthenticated(page, await createUser(request), '/moviesdb/list/854');
    await expect(page.getByText('Genre: Comedy')).toBeVisible();

    await page.getByRole('link', { name: 'Add this movie to favorite' }).click();

    await expect(page.locator('select[name="genre"]')).toHaveValue('comedy');
  });

  test('UI-21 [RF03] falha do TMDB (chave inválida) é exibida ao usuário', async ({ page, request }) => {
    await stubTmdb(page, { failWith: 401 });
    await openAuthenticated(page, await createUser(request), '/moviesdb/list');

    await expect(page.getByText('Status - 401')).toBeVisible();
    await expect(page.getByText(/Invalid API key/)).toBeVisible();
  });
});
