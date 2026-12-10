import logging
from typing import List
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, get_db
from app.core.config import settings
from app.core.consent import require_photo_consent
from app.core.rate_limit import limit_upload
from app.models import measurements as measurements_model
from app.models import schemas
from app.models.user import User
from app.services.image_service import ImageService, InvalidImageError, NoPersonFoundError
from app.services.prediction_service import PredictionService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/measurements")

HEIGHT_RANGE_CM = (100.0, 250.0)
WEIGHT_RANGE_KG = (25.0, 400.0)

image_service = ImageService()
prediction_service = PredictionService()


async def _read_photo(photo: UploadFile) -> bytes:
    """Read an upload, refusing files above ``MAX_IMAGE_SIZE`` with a 413."""
    data = await photo.read(settings.MAX_IMAGE_SIZE + 1)
    if len(data) > settings.MAX_IMAGE_SIZE:
        limit_mb = settings.MAX_IMAGE_SIZE // (1024 * 1024)
        raise HTTPException(status_code=413, detail=f"Each photo must be at most {limit_mb} MB")
    return data


@router.post("/", response_model=schemas.BodyMeasurementResponse)
def create_measurement(
    measurement: schemas.BodyMeasurementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Criar uma nova medida corporal para o usuário autenticado"""
    new_measurement = measurements_model.BodyMeasurement(
        id=str(uuid4()),
        user_id=current_user.id,
        **measurement.model_dump(),
    )

    db.add(new_measurement)
    db.commit()
    db.refresh(new_measurement)

    return new_measurement


@router.get("/", response_model=List[schemas.BodyMeasurementResponse])
def get_user_measurements(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    """Obter todas as medidas corporais do usuário autenticado"""
    measurements = (
        db.query(measurements_model.BodyMeasurement)
        .filter(measurements_model.BodyMeasurement.user_id == current_user.id)
        .order_by(measurements_model.BodyMeasurement.timestamp.desc())
        .all()
    )

    return measurements


@router.get("/{measurement_id}", response_model=schemas.BodyMeasurementResponse)
def get_measurement(
    measurement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Obter uma medida corporal específica do usuário autenticado"""
    measurement = (
        db.query(measurements_model.BodyMeasurement)
        .filter(
            measurements_model.BodyMeasurement.id == measurement_id,
            measurements_model.BodyMeasurement.user_id == current_user.id,
        )
        .first()
    )

    if not measurement:
        raise HTTPException(status_code=404, detail="Measurement not found")

    return measurement


@router.put("/{measurement_id}", response_model=schemas.BodyMeasurementResponse)
def update_measurement(
    measurement_id: str,
    measurement_update: schemas.BodyMeasurementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Atualizar uma medida corporal específica do usuário autenticado"""
    measurement = (
        db.query(measurements_model.BodyMeasurement)
        .filter(
            measurements_model.BodyMeasurement.id == measurement_id,
            measurements_model.BodyMeasurement.user_id == current_user.id,
        )
        .first()
    )

    if not measurement:
        raise HTTPException(status_code=404, detail="Measurement not found")

    # Atualizar apenas os campos fornecidos
    for field, value in measurement_update.dict(exclude_unset=True).items():
        setattr(measurement, field, value)

    db.commit()
    db.refresh(measurement)

    return measurement


@router.delete("/{measurement_id}")
def delete_measurement(
    measurement_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Deletar uma medida corporal específica do usuário autenticado"""
    measurement = (
        db.query(measurements_model.BodyMeasurement)
        .filter(
            measurements_model.BodyMeasurement.id == measurement_id,
            measurements_model.BodyMeasurement.user_id == current_user.id,
        )
        .first()
    )

    if not measurement:
        raise HTTPException(status_code=404, detail="Measurement not found")

    db.delete(measurement)
    db.commit()

    return {"message": "Measurement deleted successfully"}


@router.post("/upload-photos", dependencies=[Depends(require_photo_consent), Depends(limit_upload)])
async def upload_photos_and_calculate(
    height: float = Form(...),
    weight: float = Form(...),
    gender: str = Form(""),
    front_photo: UploadFile = File(...),
    side_photo: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Estimate measurements from a front and a side photo.

    ``gender`` may be ``male`` or ``female`` (more accurate) or anything else,
    in which case only height and weight are used.
    """
    if not HEIGHT_RANGE_CM[0] <= height <= HEIGHT_RANGE_CM[1]:
        raise HTTPException(
            status_code=422,
            detail="Height must be between "
            f"{HEIGHT_RANGE_CM[0]:.0f} and {HEIGHT_RANGE_CM[1]:.0f} cm",
        )
    if not WEIGHT_RANGE_KG[0] <= weight <= WEIGHT_RANGE_KG[1]:
        raise HTTPException(
            status_code=422,
            detail="Weight must be between "
            f"{WEIGHT_RANGE_KG[0]:.0f} and {WEIGHT_RANGE_KG[1]:.0f} kg",
        )

    front_image_data = await _read_photo(front_photo)
    side_image_data = await _read_photo(side_photo)

    try:
        # Processar ambas as imagens
        processed_front = await image_service.process_image(front_image_data)
        processed_side = await image_service.process_image(side_image_data)

        # Inicializar modelo se necessário
        if not prediction_service.is_model_loaded():
            await prediction_service.initialize()

        # Predizer medidas com as duas imagens
        predicted_measurements = await prediction_service.predict(
            processed_front, processed_side, height, weight, gender=gender
        )

        # Salvar no banco como antes
        new_measurement = measurements_model.BodyMeasurement(
            id=str(uuid4()),
            user_id=current_user.id,
            height_cm=height,
            weight_kg=weight,
            chest_cm=predicted_measurements.get("chest"),
            waist_cm=predicted_measurements.get("waist"),
            hip_cm=predicted_measurements.get("hip"),
            thigh_cm=predicted_measurements.get("thigh"),
            bicep_cm=predicted_measurements.get("bicep"),
            ankle_cm=predicted_measurements.get("ankle"),
            arm_length_cm=predicted_measurements.get("arm-length"),
            calf_cm=predicted_measurements.get("calf"),
            forearm_cm=predicted_measurements.get("forearm"),
            leg_length_cm=predicted_measurements.get("leg-length"),
            shoulder_breadth_cm=predicted_measurements.get("shoulder-breadth"),
            shoulder_to_crotch_cm=predicted_measurements.get("shoulder-to-crotch"),
            wrist_cm=predicted_measurements.get("wrist"),
        )

        db.add(new_measurement)
        db.commit()
        db.refresh(new_measurement)

        return {
            "success": True,
            "measurement": new_measurement,
            "model": {
                "name": prediction_service.model_name,
                "used_gender": gender.strip().lower() in ("male", "female"),
            },
            "message": "Photos uploaded and measurements calculated successfully",
        }

    except (NoPersonFoundError, InvalidImageError) as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception:
        # The cause goes to the server log only; clients get a generic message.
        logger.exception("Photo processing failed")
        raise HTTPException(status_code=500, detail="Error processing photos")
