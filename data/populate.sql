\COPY aeroporto(codigo, nome, cidade, pais) FROM 'aeroportos.csv' DELIMITER ',' CSV HEADER;
\COPY aviao(no_serie, modelo) FROM 'avioes.csv' DELIMITER ',' CSV HEADER;
\COPY assento(lugar, no_serie, prim_classe) FROM 'assentos.csv' DELIMITER ',' CSV HEADER;
\COPY voo(no_serie, hora_partida, hora_chegada, partida, chegada) FROM 'voos.csv' DELIMITER ',' CSV HEADER;
\COPY venda(nif_cliente, balcao, hora) FROM 'vendas.csv' DELIMITER ',' CSV HEADER;
\COPY bilhete(voo_id, codigo_reserva, nome_passegeiro, preco, prim_classe, lugar, no_serie) FROM 'bilhetes.csv' DELIMITER ',' CSV HEADER NULL AS 'NULL';