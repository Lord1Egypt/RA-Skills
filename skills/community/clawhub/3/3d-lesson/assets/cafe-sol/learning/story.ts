import script from '../story.json'
import { names as clients } from '../simulation/engine'
export const staff = {
  Bruno: [
    'Proprietário',
    'Observa a operação e decide onde investir.',
    '#d78e39',
    '#edaa79',
    '#503737',
  ],
  Mariana: [
    'Gerente',
    'Mede as capacidades e compara os resultados.',
    '#f4dab1',
    '#efaf80',
    '#8c3926',
  ],
  Fernanda: [
    'Caixa',
    'Registra e cobra um pedido a cada 15 segundos.',
    '#f4e2b8',
    '#f2ac7b',
    '#523134',
  ],
  Pedro: [
    'Auxiliar',
    'Assume o segundo caixa ou ajuda Lucas na entrega.',
    '#d09148',
    '#ffc28a',
    '#854928',
  ],
  Ana: [
    'Barista',
    'Mantém a primeira máquina em operação.',
    '#fcdbb8',
    '#b8754c',
    '#30202a',
  ],
  Rafael: [
    'Barista',
    'Assume a segunda máquina quando ela é instalada.',
    '#c37949',
    '#dc9769',
    '#392331',
  ],
  Lucas: [
    'Retirada',
    'Confere o número, chama o cliente e entrega o expresso.',
    '#edca8c',
    '#8e4e30',
    '#271d29',
  ],
  Juliana: [
    'Estoque',
    'Repõe grãos, leite e copos.',
    '#e5a567',
    '#87432e',
    '#301e28',
  ],
}
export type Name = string
export type Point = [number, number]
export const names = Object.keys(staff)
export const story = script
export function look(name: string) {
  const i = clients.indexOf(name)
  return i < 0
    ? staff[name]
    : [
        'Cliente',
        '',
        [
          '#ce5533',
          '#4376aa',
          '#f1ad32',
          '#548581',
          '#ae738b',
          '#3a474a',
          '#9d4256',
          '#5368a4',
          '#8eab65',
          '#c06941',
          '#daafb7',
          '#288c89',
          '#ad773a',
        ][i % 13],
        ['#f7b88e', '#914c31', '#bd7651', '#f2a875', '#dd9061'][i % 5],
        [
          '#5d3223',
          '#211e26',
          '#ba6b34',
          '#553c3b',
          '#e7b972',
          '#883d25',
          '#342425',
        ][i % 7],
      ]
}
