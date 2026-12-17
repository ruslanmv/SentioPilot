import {test, expect} from '@playwright/test';

test('local studio: no mandatory login, demo, evidence assistant, history and mobile', async ({page}) => {
  const errors=[];
  page.on('pageerror', e=>errors.push(e.message));
  await page.goto('http://127.0.0.1:8765');
  await expect(page.getByRole('heading',{name:'Understand what people really think.'})).toBeVisible();
  await expect(page.getByRole('button',{name:'My Channel Optional'}).first()).toBeVisible();
  await page.getByRole('textbox',{name:'YouTube video URL'}).fill('https://www.youtube.com/watch?v=481aTyNjJwM');
  await page.getByRole('button',{name:'Analyze',exact:true}).click();
  await expect(page.getByRole('dialog',{name:'Research settings'})).toBeVisible();
  await expect(page.getByRole('button',{name:'Analyze video'})).toBeDisabled();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await page.screenshot({path:'test-results/home-desktop.png',fullPage:true});
  await page.getByRole('button',{name:'Try the offline demo'}).click();
  await expect(page.getByRole('heading',{name:'Conversation insights'})).toBeVisible({timeout:90000});
  await page.getByRole('button',{name:'Ask report',exact:true}).click();
  await page.getByRole('button',{name:'What are the main themes?'}).click();
  await expect(page.getByText('Largest themes in this collected sample:',{exact:false})).toBeVisible();
  await expect(page.getByText('No cloud requests.',{exact:false})).toBeVisible();
  const evidence=page.getByRole('button',{name:/View evidence/}).first();
  if(await evidence.count()){
    await evidence.click();
    await expect(page.getByRole('heading',{name:'Evidence library'})).toBeVisible();
  }
  await page.screenshot({path:'test-results/report-desktop.png',fullPage:true});
  await page.getByRole('button',{name:'History',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Research history'})).toBeVisible();
  await page.getByRole('button',{name:/Synthetic example Offline demonstration/}).click();
  await expect(page.getByRole('heading',{name:'Conversation insights'})).toBeVisible();
  await page.getByRole('button',{name:'New research',exact:true}).click();
  await page.setViewportSize({width:390,height:844});
  await expect(page.getByRole('textbox',{name:'YouTube video URL'})).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);
  await page.screenshot({path:'test-results/home-mobile.png',fullPage:true});
  expect(errors).toEqual([]);
});

test('public demo exposes no channel connection or settings',async ({page})=>{
  await page.route('**/api/bootstrap',route=>route.fulfill({json:{mode:'demo',requires_access_key:false}}));
  await page.goto('http://127.0.0.1:8765');
  await expect(page.getByRole('button',{name:'Run offline demo'})).toBeVisible();
  await expect(page.getByRole('button',{name:/My Channel/})).toHaveCount(0);
  await expect(page.getByRole('button',{name:'Settings',exact:true})).toHaveCount(0);
});

for(const width of [320,375,430]){
 test('mobile '+width+'px: thumb navigation, input and report chat',async ({page})=>{
  await page.setViewportSize({width,height:800});
  await page.goto('http://127.0.0.1:8765');
  const nav=page.getByRole('navigation',{name:'Research',exact:true});
  await expect(nav).toBeVisible();
  expect(await nav.evaluate(el=>getComputedStyle(el).position)).toBe('fixed');
  const input=page.getByRole('textbox',{name:'YouTube video URL'});
  await expect(input).toBeVisible();
  expect((await input.boundingBox()).height).toBeGreaterThanOrEqual(44);
  await input.fill('https://www.youtube.com/watch?v=481aTyNjJwM');
  const analyze=page.getByRole('button',{name:'Analyze',exact:true});
  expect((await analyze.boundingBox()).height).toBeGreaterThanOrEqual(44);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width+1);
  await analyze.click();
  await expect(page.getByRole('dialog',{name:'Research settings'})).toBeVisible();
  await page.getByRole('button',{name:'Close settings'}).click();
  await page.getByRole('button',{name:'Try the offline demo'}).click();
  await expect(page.getByRole('heading',{name:'Conversation insights'})).toBeVisible({timeout:90000});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width+1);
  await page.getByRole('button',{name:'Ask report',exact:true}).click();
  const assistant=page.getByRole('dialog',{name:'Ask your report'});
  await expect(assistant).toBeVisible();
  expect((await assistant.boundingBox()).width).toBeGreaterThanOrEqual(width-1);
  await assistant.getByRole('button',{name:'What are the main themes?'}).click();
  await expect(assistant.getByText('Largest themes in this collected sample:',{exact:false})).toBeVisible();
  await page.screenshot({path:'test-results/mobile-chat-'+width+'.png'});
  await assistant.getByRole('button',{name:'Close assistant'}).click();
  await expect(assistant).toHaveCount(0);
  await page.getByRole('button',{name:'Ask report',exact:true}).click();
  await expect(assistant.getByText('Largest themes in this collected sample:',{exact:false})).toBeVisible();
  const citation=assistant.getByRole('button',{name:/View evidence/}).first();
  if(await citation.count()){
   await citation.click();
   await expect(page.getByRole('heading',{name:'Evidence library'})).toBeVisible();
   await expect(assistant).toHaveCount(0);
  }else await assistant.getByRole('button',{name:'Close assistant'}).click();
  await page.screenshot({path:'test-results/mobile-report-'+width+'.png',fullPage:true});
  await nav.getByRole('button',{name:'History',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Research history'})).toBeVisible();
 });
}

test('production workspace offers real research only',async ({page})=>{
  await page.route('**/api/bootstrap',route=>route.fulfill({json:{mode:'private',requires_access_key:true}}));
  await page.route('**/api/settings',route=>route.fulfill({json:{youtube_configured:false,cloud_configured:false,model:'offline'}}));
  await page.route('**/api/history',route=>route.fulfill({json:[]}));
  await page.goto('http://127.0.0.1:8765');
  await page.getByLabel('Workspace access key').fill('test-access-key');
  await page.getByRole('button',{name:'Open workspace'}).click();
  await expect(page.getByRole('textbox',{name:'YouTube video URL'})).toBeVisible();
  await expect(page.getByRole('button',{name:/demo|example link/i})).toHaveCount(0);
  await page.screenshot({path:'test-results/production-home.png'});
  await page.getByRole('textbox',{name:'YouTube video URL'}).fill('https://www.youtube.com/watch?v=481aTyNjJwM');
  await page.getByRole('button',{name:'Analyze',exact:true}).click();
  await expect(page.getByRole('dialog',{name:'Research settings'})).toBeVisible();
  await expect(page.getByRole('button',{name:/demo/i})).toHaveCount(0);
  await page.getByRole('button',{name:'Close settings'}).click();
  await page.getByRole('navigation',{name:'Research',exact:true}).getByRole('button',{name:'History'}).click();
  await expect(page.getByRole('heading',{name:'No completed research yet'})).toBeVisible();
  await expect(page.getByRole('button',{name:/demo/i})).toHaveCount(0);
});
test('unconfigured production displays setup rather than demo',async ({page})=>{
  await page.route('**/api/bootstrap',route=>route.fulfill({json:{mode:'private',requires_access_key:true,configuration_required:true}}));
  await page.goto('http://127.0.0.1:8765');
  await expect(page.getByRole('heading',{name:'Workspace setup'})).toBeVisible();
  await expect(page.getByRole('button',{name:/demo/i})).toHaveCount(0);
  await expect(page.getByRole('textbox',{name:'YouTube video URL'})).toHaveCount(0);
});

test('Hugging Face private workspace opens without a second password',async ({page})=>{
  await page.route('**/api/bootstrap',route=>route.fulfill({json:{mode:'private',requires_access_key:false}}));
  await page.route('**/api/settings',route=>route.fulfill({json:{youtube_configured:false,cloud_configured:false,model:'offline'}}));
  await page.route('**/api/history',route=>route.fulfill({json:[]}));
  await page.goto('http://127.0.0.1:8765');
  await expect(page.getByRole('textbox',{name:'YouTube video URL'})).toBeVisible();
  await expect(page.getByLabel('Workspace access key')).toHaveCount(0);
  await expect(page.getByRole('button',{name:/demo/i})).toHaveCount(0);
});

test('public landing and personal workspace onboarding',async ({page})=>{
  await page.route('**/api/bootstrap',route=>route.fulfill({json:{mode:'private',requires_access_key:false,public_accounts:true,signed_in:false,login_available:true}}));
  await page.goto('http://127.0.0.1:8765');
  await expect(page.getByRole('link',{name:/Continue with Hugging Face/})).toBeVisible();
  await expect(page.getByRole('textbox',{name:'Workspace access key'})).toHaveCount(0);
  await page.screenshot({path:'test-results/public-landing.png'});
  await page.unroute('**/api/bootstrap');
  await page.route('**/api/bootstrap',route=>route.fulfill({json:{mode:'private',requires_access_key:false,public_accounts:true,signed_in:true,username:'researcher',login_available:true}}));
  await page.route('**/api/settings',route=>route.fulfill({json:{youtube_configured:false,cloud_configured:false,model:'offline'}}));
  await page.route('**/api/history',route=>route.fulfill({json:[]}));
  await page.route('**/api/pair',route=>route.fulfill({json:{paired:true,models:['personal-model']}}));
  await page.reload();
  await page.getByRole('textbox',{name:'YouTube video URL'}).fill('https://www.youtube.com/watch?v=481aTyNjJwM');
  await page.getByRole('button',{name:'Analyze',exact:true}).click();
  await expect(page.getByRole('dialog',{name:'Research settings'})).toBeVisible();
  await page.getByLabel('Use AI to develop deeper insights and specialist chapters.').check();
  await page.getByLabel('Device pairing code').fill('ABCDEFGH');
  await page.getByRole('button',{name:'Connect OllaBridge',exact:true}).click();
  await expect(page.getByLabel('AI model')).toHaveValue('personal-model');
  await page.screenshot({path:'test-results/public-pairing.png'});
});
