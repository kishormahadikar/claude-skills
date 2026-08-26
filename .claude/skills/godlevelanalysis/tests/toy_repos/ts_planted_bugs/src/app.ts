export const TOKEN: any = 1
const SECRET: any = 2
const VALUE: any = 3

console.log(TOKEN)

export function unusedExport(): number {
  return 42
}

export function main(input: any) {
  if (input == null) {
    return  // PLANTED: silent bare return
  }
  return input.value
}
