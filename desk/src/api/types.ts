// Short names for the generated contract types. Nothing here is hand-written
// shape: every type is taken from contract.d.ts, which is generated from
// ../contract/openapi.yaml.
import type { components } from './contract'

type Schemas = components['schemas']

export type DocumentSummary = Schemas['DocumentSummary']
export type DocumentDetail = Schemas['DocumentDetail']
export type Fact = Schemas['Fact']
export type Flag = Schemas['Flag']
export type FlagCode = Schemas['FlagCode']
export type Citation = Schemas['Citation']
export type PdfCitation = Schemas['PdfCitation']
export type XlsxCitation = Schemas['XlsxCitation']
export type Evidence = Schemas['Evidence']
export type Confidence = Schemas['Confidence']
export type Value = Schemas['Value']
export type Metric = Schemas['Metric']
export type Basis = Schemas['Basis']
export type EntityLevel = Schemas['EntityLevel']
export type Decision = Schemas['Decision']
export type DecisionCreate = Schemas['DecisionCreate']
export type SheetGrid = Schemas['SheetGrid']
export type SheetCell = Schemas['SheetCell']
export type Problem = Schemas['Problem']
export type Severity = Flag['severity']
