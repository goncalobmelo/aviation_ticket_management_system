\COPY aeroporto(codigo, nome, cidade, pais) FROM 'aeroportos.csv' DELIMITER ',' CSV HEADER;
\COPY aviao(no_serie, modelo) FROM 'avioes.csv' DELIMITER ',' CSV HEADER;
\COPY assento(lugar, no_serie, prim_classe) FROM 'assentos.csv' DELIMITER ',' CSV HEADER;
\COPY voo(id, no_serie, hora_partida, hora_chegada, partida, chegada) FROM 'voos.csv' DELIMITER ',' CSV HEADER;
\COPY venda(id, data, nif) FROM 'vendas.csv' DELIMITER ',' CSV HEADER;
\COPY bilhete(id, nome_passageiro, id_venda, id_voo, lugar) FROM 'bilhetes.csv' DELIMITER ',' CSV HEADER;