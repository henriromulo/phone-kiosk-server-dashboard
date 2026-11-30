# Kiosk para acompanhamento do servidor

Totem para acompanhar, ligar o servidor e mudar musicas no aplicativo do spotify

## Objetivo

Desenvolver um kiosk pessoal para controlar a função de ligar o servidor quando necessario, acompanhar seus apontamentos como memoria e utilização de dos recursos do sistema operacional controlador das maquinas virtuaias e recursos da maquina.

A documentação registra o que foi executado, as configurações aplicadas
e os resultados validados, separando as atividades concluídas das pendências.

## Visão geral do ambiente

O kiosk utiliza Motorola One com versão do android 10:

| Máquina | Função |
|---|---|
| Motorola One | Gerenciador de Spotfy,ligar e acompanhar estatisticas do servidor |



## Tecnologias

Aplicativos

No celular

F-Droid: loja de apps de código aberto, de onde instalamos o Termux.
Termux: terminal Linux para Android, onde o painel roda em segundo plano.
Termux:Boot: inicia o painel automaticamente quando o celular liga.
Fully Kiosk Browser: mostra o painel em tela cheia, mantém a tela acesa e reabre a página se travar.
Spotify: o player de música que o painel controla.
Chrome: usado nos testes e no login do Spotify.

No PC/servidor

Proxmox VE 9: o sistema que está sendo monitorado.
Interface web e Shell do Proxmox: onde criamos usuário, token e permissões.
Spotify for Developers (dashboard): onde criamos o app que gera o Client ID.
Linguagens e bibliotecas
Python: linguagem do servidor do painel.
Flask: servidor web leve que entrega a página e as rotas.
requests: faz as chamadas às APIs do Proxmox e do Spotify.
wakeonlan: envia o pacote que liga o PC.
urllib3: só para silenciar o aviso do certificado autoassinado do Proxmox.
HTML, CSS e JavaScript (sem frameworks): a tela do painel. O CSS usa grid e unidades relativas (vmin) para o layout se adaptar ao tamanho e à rotação da tela. O JavaScript atualiza status e música a cada poucos segundos.
Protocolos e conceitos
Wake-on-LAN (magic packet): liga o PC pela rede, por cabo.
API REST do Proxmox com API Token: lê CPU, memória e tempo ligado.
Controle de acesso do Proxmox: usuário monitor@pve, role PVEAuditor (somente leitura) e token sem Privilege Separation.
Spotify Web API: lê a música atual e envia comandos de play, pausa e troca de faixa.
OAuth 2.0 com PKCE: o login do Spotify, sem precisar de client secret.
HTTPS com certificado autoassinado: a conexão local com o Proxmox.
localStorage do navegador: guarda a escolha de layout (automático, paisagem ou retrato).
Ferramentas de linha de comando
ethtool: verifica e ativa o Wake-on-LAN na placa de rede.
curl: testa o token da API do Proxmox.
nano: edita o painel.py e outros arquivos no Termux.
pkg e pip: instalam pacotes no Termux e bibliotecas do Python.
Como as peças se conectam

O Fully Kiosk mostra a página, que é servida pelo Flask no Termux. O Flask fala com o Proxmox pela API para o monitoramento, envia o Wake-on-LAN para ligar o PC e fala com o Spotify pela Web API para mostrar e controlar a música.

Se for para documentar ou apresentar o projeto, posso montar isso em um arquivo, como PDF ou documento.

## Andamento


Novos documentos, scripts e evidências serão adicionados conforme
as atividades forem executadas e revisadas.
