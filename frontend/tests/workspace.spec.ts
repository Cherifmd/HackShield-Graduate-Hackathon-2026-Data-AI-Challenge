import {test,expect,Page} from '@playwright/test';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';

async function managerLogin(page:Page){
  // Keep operator credentials out of browser fields, traces and screenshots.
  const access=JSON.parse(readFileSync(process.env.MANAGER_ACCESS_FILE||resolve('..','.runtime','docker-manager-access.json'),'utf8'));
  const response=await page.request.post('/api/auth/login',{data:{username:access.username,password:access.password}});
  expect(response.status()).toBe(200);
  await page.goto('/');
  await expect(page.getByRole('heading',{name:'Des décisions qui s’expliquent.'})).toBeVisible();
}

test('dossier normal, preuves, lettre et revues',async({page})=>{
  const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
  let firstList=true;
  await page.route('**/api/claims',async route=>{if(firstList){firstList=false;await new Promise(resolve=>setTimeout(resolve,3000))}await route.continue()});
  await managerLogin(page);
  await page.getByRole('button',{name:'01 Collision documentée CLM-SYN-001'}).click();
  await page.getByRole('button',{name:'Analyser le dossier'}).click();
  await expect(page.locator('.workflow-banner')).toContainText('À valider',{timeout:90000});
  await expect(page.getByRole('heading',{name:'Couverture proposée'})).toBeVisible({timeout:90000});
  await expect(page.locator('.amount')).toContainText(/1\s550/);
  await expect(page.getByLabel('Dossier sélectionné')).toHaveValue('CLM-SYN-001');
  const source=await page.locator('.evidence.cited a').first().getAttribute('href');
  expect((await page.request.get(source!)).ok()).toBeTruthy();
  const pdf=await page.request.get('/api/claims/CLM-SYN-001/letter');expect(pdf.headers()['content-type']).toContain('application/pdf');
  await page.screenshot({path:'../results/ui-desktop.png',fullPage:true,animations:'disabled'});
  await page.getByRole('button',{name:'02 Pièce manquante CLM-SYN-002'}).click();
  await page.getByRole('button',{name:'Analyser le dossier'}).click();
  await expect(page.getByRole('heading',{name:'Décision en attente'})).toBeVisible({timeout:90000});
  await expect(page.locator('.risk')).toContainText('Indisponible');
  await page.getByRole('button',{name:'03 Informations contradictoires CLM-SYN-003'}).click();
  await page.getByRole('button',{name:'Analyser le dossier'}).click();
  await expect(page.locator('.decision-panel')).toContainText('Vérification spécialisée',{timeout:90000});
  expect(errors).toEqual([]);
});

test('client mobile, complément, réanalyse, validation et PDF',async({page,browser})=>{
  await page.setViewportSize({width:390,height:844});
  await page.goto('/');
  await page.getByRole('button',{name:'Créer un compte client fictif'}).click();
  await page.getByLabel('Identifiant',{exact:true}).fill('client-'+Date.now());
  await page.getByLabel('Mot de passe',{exact:true}).fill('synthetic-test-password');
  await page.getByRole('button',{name:'Créer mon espace client',exact:true}).click();
  await page.getByRole('button',{name:'Déposer un dossier'}).first().click();
  const id='CLM-E2E-'+Date.now();
  await page.getByLabel('Identifiant fictif').fill(id);
  await page.getByLabel('Description de l’événement').fill('Collision en stationnement.');
  await page.getByLabel('Je confirme').check();
  await page.getByRole('button',{name:'Recevoir le dossier'}).click();
  await expect(page.getByRole('status')).toContainText('Dossier reçu');
  await page.getByRole('button',{name:'Analyser le dossier'}).click();
  await expect(page.locator('.workflow-banner')).toContainText('Revue gestionnaire',{timeout:60000});
  expect((await page.request.get(`/api/claims/${id}/letter`)).status()).toBe(409);
  const managerContext=await browser.newContext({baseURL:process.env.BASE_URL||'http://localhost:3000'});
  const manager=await managerContext.newPage();
  await managerLogin(manager);
  await manager.getByLabel('Dossier sélectionné').selectOption(id);
  await manager.getByText('Demander un complément au client',{exact:true}).click();
  await manager.getByLabel('Message au client').fill('Merci de joindre le devis détaillé TTC.');
  await manager.getByRole('button',{name:'Envoyer la demande de complément'}).click();
  await expect(page.locator('.workflow-banner')).toContainText('Complément demandé');
  await page.getByText('Compléter mon dossier',{exact:true}).click();
  await page.getByLabel('Pièces complémentaires').setInputFiles({name:'devis.txt',mimeType:'text/plain',buffer:Buffer.from('Montant total TTC : 1 850 EUR\nDate du devis : 2026-11-17')});
  await page.getByLabel('Motif de la modification').fill('Ajout du devis demandé.');
  await page.getByRole('button',{name:'Enregistrer la nouvelle révision'}).click();
  await expect(page.locator('.workflow-banner')).toContainText('Révision 2');
  await page.getByRole('button',{name:'Analyser le dossier'}).click();
  await expect(manager.getByRole('heading',{name:'Couverture proposée'})).toBeVisible({timeout:60000});
  await manager.getByLabel('Justification de la validation').fill('Devis, déclaration et garanties vérifiés.');
  await manager.getByRole('button',{name:'Valider la décision et la lettre'}).click();
  await expect(page.locator('.workflow-banner')).toContainText('Décision validée');
  await expect(page.locator('.amount')).toContainText(/1\s550/);
  const pdf=await page.request.get(`/api/claims/${id}/letter`);expect(pdf.status()).toBe(200);expect((await pdf.body()).subarray(0,5).toString()).toBe('%PDF-');
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
  await page.screenshot({path:'../results/ui-mobile.png',fullPage:true});
  await managerContext.close();
});

test('tableaux des mesures et traitements',async({page})=>{
  await managerLogin(page);
  await page.getByRole('button',{name:'Mesures & évaluation'}).click();
  await expect(page.locator('.metric-cards')).toContainText('Décisions publiques');
  await expect(page.locator('.measure-table tbody tr')).toHaveCount(4);
  await page.screenshot({path:'../results/ui-metrics.png',fullPage:true});
  await page.getByRole('button',{name:'Suivi des traitements'}).click();
  await expect(page.getByRole('heading',{name:'Activité opérationnelle'})).toBeVisible();
  await expect(page.locator('.metric-cards')).toContainText('Terminés');
  await expect(page.getByText('Coût : non mesuré',{exact:false})).toBeVisible();
});
