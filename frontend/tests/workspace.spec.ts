import {test,expect} from '@playwright/test';

test('dossier normal, preuves, lettre et cas incomplet',async({page,request})=>{
  const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto('/');
  await expect(page.getByRole('heading',{name:'Des décisions qui s’expliquent.'})).toBeVisible();
  await page.getByRole('button',{name:'Analyser le dossier'}).click();
  await expect(page.getByRole('heading',{name:'Couverture proposée'})).toBeVisible({timeout:60000});
  await expect(page.locator('.amount')).toContainText(/1\s550/);
  const source=await page.locator('.evidence.cited').first().getAttribute('href');
  const response=await request.get(source!);expect(response.ok()).toBeTruthy();
  const pdf=await request.get('/api/claims/CLM-SYN-001/letter');expect(pdf.headers()['content-type']).toContain('application/pdf');
  await page.screenshot({path:'../results/ui-desktop.png',fullPage:true});
  await page.getByRole('button',{name:'02 Pièce manquante CLM-SYN-002'}).click();
  await page.getByRole('button',{name:'Analyser le dossier'}).click();
  await expect(page.getByRole('heading',{name:'Décision en attente'})).toBeVisible({timeout:60000});
  await expect(page.locator('.risk')).toContainText('Indisponible');
  await page.getByText('Informations contradictoires',{exact:true}).click();
  await page.getByRole('button',{name:'Analyser le dossier'}).click();
  await expect(page.locator('.decision-panel')).toContainText('Vérification spécialisée',{timeout:60000});
  expect(errors).toEqual([]);
});

test('réception incomplète et vue mobile sans débordement',async({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.goto('/');
  await page.getByRole('button',{name:'Déposer un dossier'}).click();
  await page.getByLabel('Identifiant fictif').fill('CLM-E2E-'+Date.now());
  await page.getByRole('button',{name:'Recevoir le dossier'}).click();
  await expect(page.getByRole('status')).toContainText('Dossier reçu');
  await page.getByRole('button',{name:'Analyser le dossier'}).click();
  await expect(page.getByRole('heading',{name:'Décision en attente'})).toBeVisible({timeout:60000});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
  await page.screenshot({path:'../results/ui-mobile.png',fullPage:true});
});

test('tableau des mesures lisible',async({page})=>{
  await page.goto('/');
  await page.getByRole('button',{name:'Mesures & évaluation'}).click();
  await expect(page.locator('.metric-cards')).toContainText('Décisions publiques');
  await expect(page.locator('.measure-table tbody tr')).toHaveCount(4);
  await expect(page.locator('.metric-cards')).toContainText('100 %');
  await page.screenshot({path:'../results/ui-metrics.png',fullPage:true});
});
