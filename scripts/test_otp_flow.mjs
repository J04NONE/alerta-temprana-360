import { chromium } from 'playwright';

const BASE_URL = 'http://localhost:8000';
const CREDENTIALS = { username: 'admin@ied.co', password: 'Demo1234!' };

async function sleep(ms) {
  return new Promise(r => setTimeout(r, ms));
}

async function main() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();

  // Capture console errors
  const consoleErrors = [];
  page.on('console', msg => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });

  try {
    console.log('1. Abriendo página de login...');
    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await sleep(1000);

    // Login
    console.log('2. Ingresando credenciales...');
    await page.fill('input[name="username"]', CREDENTIALS.username);
    await page.fill('input[name="password"]', CREDENTIALS.password);
    await page.click('button[type="submit"]');
    await page.waitForURL('**/dashboard-redirect/**', { timeout: 10000 }).catch(() => {});
    await sleep(1500);
    console.log(`   URL actual: ${page.url()}`);

    // Navigate to generate OTP
    console.log('3. Navegando a /admin/generar-otp/...');
    await page.goto(`${BASE_URL}/admin/generar-otp/`, { waitUntil: 'networkidle' });
    await sleep(1000);
    console.log(`   URL actual: ${page.url()}`);

    // Verify the page loaded correctly
    const pageTitle = await page.title();
    console.log(`   Título de página: ${pageTitle}`);

    // Check that the student table is present
    const searchInput = await page.$('#searchEstudiante');
    if (searchInput) {
      console.log('4. ✅ Tabla de búsqueda de estudiantes encontrada');

      // Check how many students are in the table
      const studentRows = await page.$$('#estudiantesTableBody tr');
      console.log(`   Estudiantes en tabla: ${studentRows.length}`);

      // Search for a student
      console.log('5. Buscando estudiante "Maria"...');
      await page.fill('#searchEstudiante', 'Maria');
      await sleep(500);

      const filteredRows = await page.$$('#estudiantesTableBody tr');
      console.log(`   Resultados del filtro: ${filteredRows.length}`);

      // Click first result
      if (filteredRows.length > 0) {
        const selectBtn = await filteredRows[0].$('.select-btn');
        if (selectBtn) {
          console.log('6. Seleccionando estudiante...');
          await selectBtn.click();
          await sleep(500);

          // Verify the student ID was filled
          const estudianteIdValue = await page.$eval('#estudianteId', el => el.value);
          console.log(`   ID de estudiante seleccionado: ${estudianteIdValue}`);

          // Verify the name display appears
          const nombreDisplay = await page.$('#estudianteNombreDisplay');
          const isVisible = await nombreDisplay.isVisible().catch(() => false);
          console.log(`   Nombre display visible: ${isVisible}`);

          if (isVisible) {
            const displayText = await nombreDisplay.textContent();
            console.log(`   Texto display: ${displayText}`);
          }

          // Generate OTP
          console.log('7. Generando token OTP...');
          const generateBtn = await page.$('#generateBtn');
          await generateBtn.click();

          // Wait for the result card to appear
          await sleep(3000);

          const otpResultCard = await page.$('#otpResultCard');
          if (otpResultCard) {
            const isResultVisible = await otpResultCard.isVisible().catch(() => false);
            console.log(`   Card resultado visible: ${isResultVisible}`);

            if (isResultVisible) {
              const tokenText = await page.$eval('#otpTokenDisplay', el => el.textContent);
              const estudianteText = await page.$eval('#otpEstudianteDisplay', el => el.textContent);
              const expiryText = await page.$eval('#otpExpiryDisplay', el => el.textContent);
              console.log(`   Token: ${tokenText}`);
              console.log(`   Estudiante: ${estudianteText}`);
              console.log(`   Válido hasta: ${expiryText}`);
              console.log('✅ FLOW COMPLETADO EXITOSAMENTE');
            }
          } else {
            console.log('❌ Card de resultado no encontrada');
            // Check for error messages
            const msgContainer = await page.$('#messageContainer');
            if (msgContainer) {
              const msgText = await msgContainer.textContent();
              console.log(`   Mensaje: ${msgText}`);
            }
          }
        }
      }
    } else {
      console.log('❌ Tabla de estudiantes no encontrada');
      // Check if there's an auth redirect
      console.log(`   URL actual: ${page.url()}`);
      const bodyText = await page.textContent('body');
      console.log(`   Body preview: ${bodyText.substring(0, 200)}`);
    }

    // Print console errors
    if (consoleErrors.length > 0) {
      console.log('\n⚠️ ERRORES DE CONSOLA:');
      consoleErrors.forEach(err => console.log(`   ${err}`));
    } else {
      console.log('✅ Sin errores de consola');
    }

  } catch (err) {
    console.error(`❌ Error: ${err.message}`);
    // Take screenshot on error
    await page.screenshot({ path: '/tmp/otp-error.png', fullPage: true });
    console.log('   Screenshot guardado en /tmp/otp-error.png');
  } finally {
    await browser.close();
  }
}

main().catch(console.error);
