import {accessToken, init, login} from '/oidc.js';

const button = document.getElementById('keycloak-login');
const status = document.getElementById('keycloak-status');
let swaggerLoaded;
const ready = new Promise(resolve => { swaggerLoaded = resolve; });
const ui = window.SwaggerUIBundle({
    dom_id: '#swagger-ui',
    url: '/openapi.json',
    validatorUrl: null,
    persistAuthorization: false,
    displayRequestDuration: true,
    docExpansion: 'list',
    onComplete: swaggerLoaded,
});

async function loadSession() {
    const response = await fetch('/config.json', {cache: 'no-store'});
    if (!response.ok) throw new Error('No se pudo leer la configuración de Keycloak.');
    const config = await response.json();
    const authenticated = await init({...config, redirectUri: new URL('/swagger', location.origin).href});
    if (authenticated) await authorize();
}

async function authorize() {
    await ready;
    ui.preauthorizeApiKey('KeycloakJWT', await accessToken());
    status.textContent = 'Swagger autorizado con Keycloak. Ya puedes usar Try it out.';
}

button.addEventListener('click', async () => {
    button.disabled = true;
    status.textContent = 'Abriendo Keycloak…';
    try {
        await login();
    } catch {
        status.textContent = 'No se pudo abrir Keycloak. Intenta de nuevo.';
        button.disabled = false;
    }
});

loadSession().catch(error => {
    status.textContent = error.message;
}).finally(() => {
    button.disabled = false;
});
