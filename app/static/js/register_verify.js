tailwind.config = { darkMode: 'class' };

if (!window.__registerVerifyLoaded) {
    window.__registerVerifyLoaded = true;

    window.addEventListener('load', async function () {
        if (window.Clerk) {
            await window.Clerk.load({
                localization: {
                    socialButtonsBlockButton__google: "Continuar con Google",
                    socialButtonsBlockButton__facebook: "Continuar con Facebook",
                    signUp: {
                        start: {
                            title: "Ãšnete a Velzia",
                            subtitle: "Crea tu cuenta y digitaliza tu restaurante"
                        }
                    },
                    formFieldLabel__firstName: "Nombre",
                    formFieldLabel__lastName: "Apellido",
                    formFieldInputPlaceholder__firstName: "Juan",
                    formFieldInputPlaceholder__lastName: "PÃ©rez",
                    formFieldLabel__emailAddress: "Correo electrÃ³nico",
                    formFieldInputPlaceholder__emailAddress: "ejemplo@velzia.com",
                    formFieldLabel__password: "ContraseÃ±a",
                    formButtonPrimary: "CONTINUAR",
                    formFieldHintText__password: "MÃ­nimo 8 caracteres, una mayÃºscula y un nÃºmero.",
                    dividerText: "o tambiÃ©n",
                    unstable__errors: {
                        password_too_short: "La contraseÃ±a es muy corta.",
                        password_missing_uppercase: "Falta una letra mayÃºscula.",
                        password_missing_number: "Falta un nÃºmero."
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
            // la landing sin sesiÃ³n).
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
        }
    });
}
