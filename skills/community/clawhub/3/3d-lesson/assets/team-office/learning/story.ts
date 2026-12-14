export const staff = {
  Fernanda: [
    'Ipê Bank · Client',
    'Fernanda represents the bank and explains what customers need.',
    '#bd6767',
    '#f4b38a',
    '#613730',
  ],
  Ana: [
    'Backend developer',
    'Ana builds the service that handles transfers.',
    '#147f78',
    '#bc7656',
    '#2e2130',
  ],
  Pedro: [
    'Frontend developer',
    'Pedro builds the screens and controls in the banking app.',
    '#d68c2e',
    '#ffbe95',
    '#784128',
  ],
  Lucas: [
    'QA analyst',
    'Lucas checks the app against the original request.',
    '#6573bb',
    '#915239',
    '#2e2130',
  ],
  Mariana: [
    'Project manager',
    'Mariana assigns work and tracks the delivery date.',
    '#234765',
    '#f2aa7d',
    '#823929',
  ],
  Rafael: [
    'DevOps engineer',
    'Rafael maintains the development, testing and production environments.',
    '#50845a',
    '#d99366',
    '#302633',
  ],
  Juliana: [
    'Process analyst',
    'Juliana maintains templates and collects lessons from past projects.',
    '#965c97',
    '#8e4e36',
    '#30202b',
  ],
  Bruno: [
    'Nuvia founder',
    'Bruno runs Nuvia Tech, the software company hired by Ipê Bank.',
    '#39617c',
    '#efb388',
    '#56505a',
  ],
} as const
export type Name = keyof typeof staff
export const names = Object.keys(staff) as Name[]
export type Point = [number, number]

import script from '../story.json'
export type Shot = {
  title: string
  actor: Name
  also?: Name[]
  seconds: number
  speech: string
  insight: string
  focus: Point
  span: number
  angle: number
}
export const story = script as Shot[]
