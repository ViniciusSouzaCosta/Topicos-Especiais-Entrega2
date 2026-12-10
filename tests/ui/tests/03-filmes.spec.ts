import { test, expect } from '@playwright/test';
import { createMovie, createUser, movieInList, openAuthenticated, uniqueTitle } from './helpers';

// Fluxo crítico 3 — Gerenciar a lista de filmes favoritos (RF04, RF05, RF06)
test.describe('Gerenciamento de filmes (RF04–RF06)', () => {
  test('UI-10 [CT14] adicionar filme com dados válidos o exibe na lista', async ({ page, request }) => {
    const user = await createUser(request);
    const title = uniqueTitle('Interestelar');
    await openAuthenticated(page, user, '/movies/list');

    await page.getByRole('link', { name: 'Create new' }).click();
    await page.getByPlaceholder('Title').fill(title);
    await page.getByPlaceholder('Homepage Url').fill('https://www.interstellarmovie.net');
    await page.getByPlaceholder('Description').fill('Exploradores viajam por um buraco de minhoca.');
    await page.locator('select[name="genre"]').selectOption('drama');
    await page.getByRole('button', { name: 'Add' }).click();

    await expect(page).toHaveURL(/\/movies\/list/);
    const item = movieInList(page, title);
    await expect(item).toBeVisible();
    await expect(item).toContainText('drama');
  });

  test('UI-11 [CT15] adicionar filme sem título mostra erro e não cria o filme', async ({ page, request }) => {
    const user = await createUser(request);
    await openAuthenticated(page, user, '/movies/list');

    await page.getByRole('link', { name: 'Create new' }).click();
    await page.locator('select[name="genre"]').selectOption('comedy');
    await page.getByRole('button', { name: 'Add' }).click();

    await expect(page.getByText('title should not be empty')).toBeVisible();
    await expect(page.getByText('Status - 400')).toBeVisible();
    await expect(page).toHaveURL(/\/movies\/create$/);
  });

  test('UI-12 [CT16] editar filme com dados válidos atualiza a lista', async ({ page, request }) => {
    const user = await createUser(request);
    const original = uniqueTitle('Matrix');
    const edited = uniqueTitle('Matrix Reloaded');
    await createMovie(request, user, { title: original, genre: 'action' });
    await openAuthenticated(page, user, '/movies/list');

    await movieInList(page, original).click();
    await page.getByRole('link', { name: 'Edit' }).click();
    await page.getByPlaceholder('Title').fill(edited);
    await page.locator('select[name="genre"]').selectOption('drama');
    await page.getByRole('button', { name: 'edit' }).click();

    await expect(movieInList(page, edited)).toBeVisible();
    await expect(movieInList(page, edited)).toContainText('drama');
    await expect(movieInList(page, original)).toHaveCount(0);
  });

  test('UI-13 [CT17] editar removendo o título mostra erro e mantém o filme', async ({ page, request }) => {
    const user = await createUser(request);
    const title = uniqueTitle('Toy Story');
    await createMovie(request, user, { title, genre: 'animation' });
    await openAuthenticated(page, user, '/movies/list');

    await movieInList(page, title).click();
    await page.getByRole('link', { name: 'Edit' }).click();
    await page.getByPlaceholder('Title').fill('');
    await page.getByRole('button', { name: 'edit' }).click();

    await expect(page.getByText('title should not be empty')).toBeVisible();
    await page.goto('/movies/list');
    await expect(movieInList(page, title)).toBeVisible();
  });

  test('UI-14 [CT18] remover filme após confirmação o tira da lista', async ({ page, request }) => {
    const user = await createUser(request);
    const removed = uniqueTitle('Filme para remover');
    const kept = uniqueTitle('Filme que fica');
    await createMovie(request, user, { title: removed });
    await createMovie(request, user, { title: kept });
    await openAuthenticated(page, user, '/movies/list');

    await movieInList(page, removed).click();
    await page.getByRole('link', { name: 'Delete' }).click();
    await expect(page.getByText('Do you really want to delete?')).toBeVisible();
    await page.getByRole('button', { name: 'Yes' }).click();

    await expect(page).toHaveURL(/\/movies\/list/);
    await expect(movieInList(page, kept)).toBeVisible();
    await expect(movieInList(page, removed)).toHaveCount(0);
  });
});
