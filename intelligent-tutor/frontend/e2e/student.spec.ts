import { expect, test, type Page } from '@playwright/test'

// Parcours d'un étudiant dans un vrai navigateur. Aucun appel au LLM (gratuit et rapide) :
// les fonctions IA (chat, génération, correction) sont couvertes par les tests backend.

const PASSWORD = 'Tuteur2026'

async function register(page: Page, name = 'Étudiant E2E') {
  const email = `e2e${Date.now()}${Math.floor(Math.random() * 1000)}@emsi.ma`
  await page.goto('/inscription')
  await page.getByLabel('Nom complet').fill(name)
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Mot de passe (8 caractères min., lettres et chiffres)').fill(PASSWORD)
  await page.getByLabel('Confirmer le mot de passe').fill(PASSWORD)
  await page.getByRole('button', { name: /créer|inscri/i }).click()
  await expect(page.getByRole('heading', { name: /Bonjour/ })).toBeVisible()
  return email
}

test('une page protégée renvoie vers la connexion', async ({ page }) => {
  await page.goto('/progression')
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByRole('heading', { name: 'Connexion' })).toBeVisible()
})

test('inscription → tableau de bord personnalisé', async ({ page }) => {
  await register(page, 'Sara Test')
  await expect(page.getByRole('heading', { name: 'Bonjour Sara 👋' })).toBeVisible()
})

test('mauvais mot de passe : message d’erreur, pas de connexion', async ({ page }) => {
  const email = await register(page)
  await page.getByText('Se déconnecter').click()
  await page.goto('/login')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Mot de passe').fill('Mauvais99')
  await page.getByRole('button', { name: 'Se connecter' }).click()
  await expect(page).toHaveURL(/\/login/)
  await expect(page.getByRole('heading', { name: 'Connexion' })).toBeVisible()
})

test('déconnexion puis reconnexion', async ({ page }) => {
  const email = await register(page)
  await page.getByText('Se déconnecter').click()
  await expect(page).toHaveURL(/\/login$/)
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Mot de passe').fill(PASSWORD)
  await page.getByRole('button', { name: 'Se connecter' }).click()
  await expect(page.getByRole('heading', { name: /Bonjour/ })).toBeVisible()
})

test('bibliothèque → matière → chapitre (cours affiché)', async ({ page }) => {
  await register(page)
  await page.getByRole('link', { name: /Bibliothèque des cours/ }).click()
  await expect(page.getByRole('heading', { name: 'Bibliothèque des cours' })).toBeVisible()
  await page.getByRole('button', { name: /^Python/ }).click()
  await page.getByRole('link', { name: /Introduction et syntaxe de base/ }).click()
  await expect(page).toHaveURL(/\/cours\/chapitre\/\d+$/)
  await expect(page.getByRole('heading', { name: 'Introduction et syntaxe de base' })).toBeVisible()
})

test('chaque page du menu s’affiche sans erreur', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await register(page)
  for (const [link, heading] of [
    ['Chat IA', /.+/],
    ['Générer un exercice', /.+/],
    ['Ma progression', 'Ma progression'],
    ['Mes résultats', /.+/],
    ['Mon profil', 'Mon profil'],
    ['Tableau de bord', /Bonjour/],
  ] as const) {
    await page.getByRole('link', { name: new RegExp(link) }).click()
    await expect(page.getByRole('heading', { level: 1 }).first()).toHaveText(heading)
  }
  expect(errors).toEqual([]) // aucune erreur JavaScript (cf. bug « destroy is not a function »)
})

test('un étudiant n’a pas accès à l’administration', async ({ page }) => {
  await register(page)
  await expect(page.getByRole('link', { name: /Administration/ })).toHaveCount(0)
  await page.goto('/admin')
  await expect(page.getByRole('heading', { name: /Bonjour/ })).toBeVisible() // renvoyé à l'accueil
})
