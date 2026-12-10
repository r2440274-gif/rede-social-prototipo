# Protótipo de rede social — app Android e servidor

Projeto experimental com o código-fonte do app Android e do servidor de API. **Este repositório não hospeda nem mantém o servidor online.** O APK não terá um backend disponível até que um servidor seja implantado e configurado separadamente.

## Downloads de teste

Após a execução do fluxo do GitHub Actions, o APK (48 KB) e um ZIP com os fontes completos estarão anexados ao [pré-lançamento experimental](https://github.com/r2440274-gif/rede-social-prototipo/releases/tag/test-apk-v0.1.0). Arquivos: `rede-social-v2.apk` e `rede-social-prototipo-source.zip`. SHA-256 do APK: `deddaf21d0da89e1af5ff418d0db19c8b3058d1820ae12a27670ca22b8095b38`.

O APK é uma compilação experimental para testes, não uma versão de produção. O Android pode pedir autorização para instalar um APK obtido fora da Play Store; instale apenas se confiar no arquivo e entender os riscos. O app pede uma URL de API; não há servidor online incluído ou contratado, então os recursos que dependem de rede não funcionarão sem um backend acessível.

## Código-fonte

- [`android/`](android/) — app Android em Java e arquivos Gradle. O arquivo Java principal foi dividido em partes de texto ordenadas `MainActivity.java.partNNN`; o Gradle as junta automaticamente antes de compilar.
- [`server/`](server/) — API experimental em Python, adaptador WSGI e testes. `server.py` junta automaticamente as partes ordenadas `server.py.partNNN`. Veja [`server/README.md`](server/README.md) para rotas, execução local e configuração.
- [Workflow de publicação](.github/workflows/publish-apk-release.yml) — valida o hash do APK, reconstrói o binário e anexa APK e fontes ao pré-lançamento usando o `GITHUB_TOKEN` do GitHub Actions.

Para compilar o app, abra `android/` no Android Studio ou use Gradle 8.9 com JDK e Android SDK instalados:

```sh
cd android
gradle assembleDebug
```

Para rodar os testes da API, com Python 3.10 ou superior:

```sh
cd server
python -m unittest -v
```

## Segurança e limites importantes

- Isto é um protótipo experimental, não um serviço pronto para o público. **Não publique nem envie fotos, vídeos, senhas ou outros dados sensíveis.**
- A indicação “18+” que aparece no app é apenas um rótulo: não existe verificação de idade. Também faltam moderação e denúncia adequadas, controles de abuso/limites de uso, controles de privacidade, política de retenção e uma revisão de segurança para produção.
- O servidor local limita a escuta a `127.0.0.1` por padrão. Os mecanismos de opção explícita descritos no README do servidor não tornam segura uma implantação pública. Não exponha a API à internet antes de uma revisão técnica, jurídica e operacional completa.
- O APK compartilhado é para testes. Não é uma publicação verificada pela Play Store nem uma compilação de produção.

O repositório não inclui chaves de assinatura, arquivos locais de configuração, banco de dados, uploads nem mídias de usuários.
