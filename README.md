# RecifeHub

## Atualização do banco de dados

Antes de publicar a API com o campo de área de conhecimento no cadastro, execute
o conteúdo de `backend/migrations/001_add_user_area_conhecimento.sql` no banco
PostgreSQL do projeto. A coluna é opcional para contas já existentes.

## Projetos publicados no Neon

Os projetos novos enviados pelo formulário são persistidos pela API Flask em
`projetos_publicados`. Para ativar esse fluxo:

1. Se ainda não executou, aplique primeiro
   `backend/migrations/001_add_user_area_conhecimento.sql` no Neon. A coluna
   ainda não existe no banco configurado para este workspace e é necessária
   pelo modelo de usuários atual.
2. Execute `backend/migrations/002_create_published_projects.sql` no mesmo banco.
   Essa migração cria uma tabela nova e não importa os dados antigos que ficaram
   salvos no `localStorage` dos navegadores.
3. Configure `DATABASE_URL` no serviço web do Render com a connection string
   PostgreSQL do mesmo projeto Neon (use a conexão pooled para o tráfego da
   aplicação). Guarde também `FLASK_SECRET_KEY` como variável secreta e defina
   `FLASK_ENV=production`.
4. Publique o backend Flask no Render e o frontend atualizado no host estático.

A API fornece `GET /api/projetos` e `GET /api/projetos/<id>` para leitura pública.
Criar (`POST`), editar (`PUT`) e excluir (`DELETE`) exigem sessão autenticada;
edição e exclusão só são permitidas ao usuário proprietário do projeto.
