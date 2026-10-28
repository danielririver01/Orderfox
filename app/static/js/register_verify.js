tailwind.config = { darkMode: 'class' };

if (!window.__registerVerifyLoaded) {
    window.__registerVerifyLoaded = true;

    async function initRegisterVerify() {
        // El SDK de Clerk viaja async: esperarlo en vez de salir en
        // silencio y dejar el spinner eterno (mismo arreglo del login).
        if (!window.Clerk) {
            const start = Date.now();
            while (!window.Clerk && Date.now() - start < 10000) {
                await new Promise(r => setTimeout(r, 100));
            }
        }

        if (window.Clerk) {
            await window.Clerk.load({
                localization: {
                    socialButtonsBlockButton__google: "Continuar con Google",
                    socialButtonsBlockButton__facebook: "Continuar con Facebook",
                    signUp: {
                        start: {
                            title: "Únete a Velzia",
                            subtitle: "Crea tu cuenta y digitaliza tu restaurante"
                        }
                    },
                    formFieldLabel__firstName: "Nombre",
                    formFieldLabel__lastName: "Apellido",
                    formFieldInputPlaceholder__firstName: "Juan",
                    formFieldInputPlaceholder__lastName: "Pérez",
                    formFieldLabel__emailAddress: "Correo electrónico",
                    formFieldInputPlaceholder__emailAddress: "ejemplo@velzia.com",
                    formFieldLabel__password: "Contraseña",
                    formButtonPrimary: "CONTINUAR",
                    formFieldHintText__password: "Mínimo 8 caracteres, una mayúscula y un número.",
                    dividerText: "o también",
                    unstable__errors: {
                        password_too_short: "La contraseña es muy corta.",
                        password_missing_uppercase: "Falta una letra mayúscula.",
                        password_missing_number: "Falta un número."
                    }
                }
            });

            if (window.Clerk.user) {
                window.location.href = window.LOGIN_URL;
                return;
            }

            const signUpDiv = document.getElementById('clerk-signup');

            // Absoluta: al completar un sign-up con Google, Clerk debe volver
            // al puente de sync (crea el usuario local) y NO a '/' (que cae en
            // la landing sin sesión).
            signUpDiv.innerHTML = ''; // fuera el placeholder SSR: Clerk monta al lado, no encima
            window.Clerk.mountSignUp(signUpDiv, {
                afterSignUpUrl: window.location.origin + '/api/sync-clerk-redirect',
                appearance: {
                    baseTheme: window.Clerk.themes ? window.Clerk.themes.dark : undefined,
                    variables: {
                        colorPrimary: '#eebf4e',
                        colorBackground: 'transparent',
                        colorText: '#f5f0eb',
                        colorTextSecondary: '#9a9088',
                        colorInputText: '#f5f0eb',
                        colorInputBackground: 'rgba(40, 34, 28, 0.9)',
                        colorNeutral: '#6b7280',
                        borderRadius: '0.75rem',
                    },
                    elements: {
                        rootBox: "w-full flex justify-center",
                        card: "w-full shadow-none border-none bg-transparent p-0",
                        headerTitle: "hidden",
                        headerSubtitle: "hidden",
                        socialButtonsBlockButton: "rounded-xl h-11 border-[rgba(238,191,78,0.2)] bg-[rgba(40,34,28,0.8)] hover:bg-[rgba(55,47,38,0.9)] hover:border-[rgba(238,191,78,0.4)] transition-all font-semibold text-[#f5f0eb]",
                        formButtonPrimary: "bg-[#eebf4e] hover:bg-[#f2ca6b] text-[#1f1809] text-sm font-bold h-12 rounded-xl shadow-[0_10px_28px_-10px_rgba(238,191,78,0.7)] transition-all",
                        footer: "hidden",
                        dividerRow: "my-5",
                        dividerText: "text-[10px] font-black text-gray-600 uppercase tracking-widest",
                        formFieldInput: 'bg-[rgba(40,34,28,0.9)] border-[rgba(238,191,78,0.2)] focus:ring-[#eebf4e]/20 focus:border-[#eebf4e] rounded-xl text-[#f5f0eb] placeholder-gray-600',
                        formFieldLabel: 'text-[#9a9088] font-medium',
                        otpCodeFieldInput: 'text-[#f5f0eb] bg-[rgba(40,34,28,0.9)] border-[rgba(238,191,78,0.25)] caret-[#eebf4e]',
                        identityPreviewEditButton: 'text-[#eebf4e]',
                        formResendCodeLink: 'text-[#eebf4e]',
                    }
                }
            });
        } else {
            const signUpDiv = document.getElementById('clerk-signup');
            if (signUpDiv) {
                signUpDiv.innerHTML = `
                    <div class="flex flex-col items-center justify-center py-12 px-6">
                        <p class="text-sm font-bold text-[#efe9dc] text-center mb-2">No pudimos cargar el registro</p>
                        <p class="text-sm text-[#b3aa97] text-center leading-relaxed mb-5">
                            Revisa tu conexión y vuelve a intentarlo.
                        </p>
                        <button onclick="window.location.reload()"
                            class="px-6 min-h-[44px] bg-[#eebf4e] hover:bg-[#f2ca6b] text-[#1f1809] rounded-xl font-bold text-sm transition-colors">
                            Intentar de nuevo
                        </button>
                    </div>
                `;
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initRegisterVerify);
    } else {
        initRegisterVerify();
    }
}
