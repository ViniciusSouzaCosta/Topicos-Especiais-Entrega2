import { test, expect } from '@playwright/test';
import { PASSWORD, openUserMenu, uniqueEmail } from './helpers';

// Fluxo crítico 1 — Cadastro de usuário (RF01)
test.describe('Cadastro de usuário (RF01)', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/signup');
  });

  test('UI-01 [CT01] cadastro com dados válidos leva à tela de login e permite entrar', async ({ page }) => {
    const email = uniqueEmail('cadastro');

    await page.getByPlaceholder('First name').fill('Ana');
    await page.getByPlaceholder('Last name').fill('Souza');
    await page.getByPlaceholder('Email address').fill(email);
    await page.getByPlaceholder('Password').fill(PASSWORD);
    await page.getByRole('button', { name: 'Sign Up' }).click();

    await expect(page).toHaveURL(/\/signin$/);

    // a conta existe de fato: o login com ela funciona
    await page.getByPlaceholder('Email address').fill(email);
    await page.getByPlaceholder('Password').fill(PASSWORD);
    await page.getByRole('button', { name: 'Sign In' }).click();
    await openUserMenu(page);
    await expect(page.getByRole('button', { name: 'Log Out' })).toBeVisible();
  });

  test('UI-02 [CT02] e-mail sem arroba é barrado e nenhuma requisição é enviada', async ({ page }) => {
    let signupRequests = 0;
    page.on('request', (req) => {
      if (req.url().endsWith('/auth/signup')) signupRequests++;
    });

    const emailInput = page.getByPlaceholder('Email address');
    await emailInput.fill('usuario.com');
    await page.getByPlaceholder('Password').fill(PASSWORD);
    await page.getByRole('button', { name: 'Sign Up' }).click();

    await expect(page).toHaveURL(/\/signup$/);
    expect(await emailInput.evaluate((el: HTMLInputElement) => el.validity.typeMismatch)).toBe(true);
    expect(signupRequests).toBe(0);
  });

  test('UI-03 [CT03] senha com 5 caracteres deve ser recusada', { tag: ['@falha-esperada', '@BUG-001'] }, async ({ page }) => {
    test.fail(true, 'BUG-001: o sistema aceita senha abaixo do mínimo de 6 caracteres');

    await page.getByPlaceholder('Email address').fill(uniqueEmail('limite'));
    await page.getByPlaceholder('Password').fill('abc12');
    await page.getByRole('button', { name: 'Sign Up' }).click();

    await expect(page.getByText('Status - 400')).toBeVisible();
    await expect(page).toHaveURL(/\/signup$/);
  });

  test('UI-04 [CT04] senha com exatamente 6 caracteres é aceita', async ({ page }) => {
    await page.getByPlaceholder('Email address').fill(uniqueEmail('limite'));
    await page.getByPlaceholder('Password').fill('abc123');
    await page.getByRole('button', { name: 'Sign Up' }).click();

    await expect(page).toHaveURL(/\/signin$/);
  });

  test('UI-05 [CT05] campos vazios exibem os erros de validação', async ({ page }) => {
    await page.getByRole('button', { name: 'Sign Up' }).click();

    await expect(page.getByText('Status - 400')).toBeVisible();
    await expect(page.getByText('email should not be empty')).toBeVisible();
    await expect(page.getByText('password should not be empty')).toBeVisible();
    await expect(page).toHaveURL(/\/signup$/);
  });
});
