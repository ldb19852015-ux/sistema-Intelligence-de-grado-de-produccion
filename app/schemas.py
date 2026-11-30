from typing import Literal

from pydantic import BaseModel, Field, field_validator


class InsumosToolInput(BaseModel):
    """Entrada validada para la herramienta de consulta y formulación de insumos."""

    producto: Literal["bondiola", "chorizo_criollo", "jamon_cocido", "salame"] = Field(
        ..., description="Producto de charcutería a formular."
    )
    peso_kg: float = Field(
        ..., gt=0, le=5000, description="Peso de referencia en kilogramos (debe ser mayor a 0)."
    )
    base_calculo: Literal["inicial", "final"] = Field(
        default="inicial",
        description="Indica si peso_kg corresponde al peso inicial de carne/masa o al peso final deseado.",
    )
    consulta_adicional: str = Field(
        default="", description="Contexto o aclaración adicional sobre el lote."
    )

    @field_validator("peso_kg")
    @classmethod
    def redondear_peso(cls, v: float) -> float:
        return round(float(v), 4)


class IngredienteCalculado(BaseModel):
    """Detalle de un ingrediente o insumo calculado."""

    nombre: str = Field(..., description="Nombre del insumo.")
    porcentaje: float | None = Field(
        default=None, description="Porcentaje sobre la base de cálculo, si aplica."
    )
    cantidad_kg: float = Field(..., ge=0, description="Cantidad en kilogramos.")
    cantidad_g: float = Field(..., ge=0, description="Cantidad en gramos.")


class InsumosToolOutput(BaseModel):
    """Salida estructurada de la herramienta de insumos y formulación."""

    producto: str = Field(..., description="Producto formulado.")
    peso_inicial_kg: float = Field(..., gt=0, description="Peso inicial requerido en kg.")
    peso_final_estimado_kg: float = Field(
        ..., gt=0, description="Peso final estimado tras merma o rendimiento en kg."
    )
    rendimiento_porcentaje: float = Field(
        ..., gt=0, description="Porcentaje de rendimiento final respecto al peso inicial."
    )
    merma_porcentaje: float = Field(
        ..., description="Porcentaje de merma esperada (negativo si hay ganancia de peso)."
    )
    ingredientes: list[IngredienteCalculado] = Field(
        default_factory=list, description="Lista de insumos calculados."
    )
    observaciones_tecnicas: list[str] = Field(
        default_factory=list, description="Notas de tripa, curado, cocción o maduración."
    )
    resumen_rag: str = Field(..., description="Síntesis técnica generada a partir del RAG.")


class CostosToolInput(BaseModel):
    """Entrada validada para la herramienta de cálculo de costos y márgenes."""

    producto: Literal["bondiola", "chorizo_criollo", "jamon_cocido", "salame"] = Field(
        ..., description="Producto a costear."
    )
    peso_inicial_kg: float = Field(
        ..., gt=0, le=5000, description="Peso inicial de carne/masa en kilogramos."
    )
    peso_final_kg: float = Field(
        ..., gt=0, description="Peso final terminado en kilogramos."
    )
    margen_objetivo_porcentaje: float = Field(
        default=35.0,
        ge=0.0,
        le=300.0,
        description="Margen de ganancia sugerido sobre el costo terminado (%).",
    )
    insumos_resumen: str = Field(
        default="", description="Resumen previo de insumos para enriquecer el análisis."
    )


class CostoItem(BaseModel):
    """Costo individual de un insumo."""

    insumo: str = Field(..., description="Nombre del insumo.")
    unidad_precio: str = Field(..., description="Unidad de cotización (kg, litro, metro).")
    precio_unitario: float = Field(..., ge=0, description="Precio unitario de referencia.")
    cantidad_utilizada: float = Field(..., ge=0, description="Cantidad utilizada en su unidad.")
    subtotal: float = Field(..., ge=0, description="Costo total del ítem.")


class CostosToolOutput(BaseModel):
    """Salida estructurada de la herramienta de costos y márgenes."""

    producto: str = Field(..., description="Producto costeado.")
    items: list[CostoItem] = Field(
        default_factory=list, description="Desglose de costos por insumo."
    )
    costo_total_elaboracion: float = Field(
        ..., ge=0, description="Costo total del lote elaborado."
    )
    costo_por_kg_elaborado: float = Field(
        ..., ge=0, description="Costo por kg sobre el peso inicial."
    )
    costo_por_kg_terminado: float = Field(
        ..., ge=0, description="Costo por kg sobre el peso final terminado."
    )
    precio_venta_sugerido_kg: float = Field(
        ..., ge=0, description="Precio de venta sugerido por kg terminado según margen."
    )
    exclusiones_y_notas: list[str] = Field(
        default_factory=list,
        description="Costos no incluidos (energía, mano de obra, envases, etc.) y aclaraciones.",
    )
    resumen_costos: str = Field(..., description="Análisis financiero redactado a partir del RAG.")