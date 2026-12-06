# Swagger UI para la API IoT

El panel sirve Swagger en `/swagger`. Nginx obtiene `/openapi.json` de FastAPI.
Para probar una ruta protegida, pulsa **Autorizar con Keycloak**. Swagger usa el
mismo flujo OIDC con PKCE que el panel y vuelve a la ruta exacta `/swagger`.
El token se conserva en memoria. El botón **Authorize** admite también un token
de acceso introducido manualmente. La API sigue comprobando el rol del usuario.

Los archivos `swagger-ui-bundle.js` y `swagger-ui.css` proceden de
[`swagger-ui-dist@5.36.0`](https://www.npmjs.com/package/swagger-ui-dist/v/5.36.0).
Se sirven localmente para que la documentación cargue sin internet y con la
política de contenido del panel. La licencia y los avisos se distribuyen con
los archivos de Swagger UI.
