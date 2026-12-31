export function isDemoDataAllowed(developmentBuild: boolean, override?: string): boolean {
  return developmentBuild && override?.trim().toLowerCase() !== "false";
}
