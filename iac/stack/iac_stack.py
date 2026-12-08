from aws_cdk import (
    # Duration,
    Stack,
    # aws_sqs as sqs,
    Aws
)
from constructs import Construct

from components.lambda_construct import LambdaConstruct
from components.dynamo_construct import DynamoConstruct
from components.apigw_construct import ApigwConstruct
from components.ssm_construct import SsmConstruct
from components.kms_construct import KMSConstruct

import os

class IacStack(Stack):

    def __init__(
        self, 
        scope: Construct, 
        stack_id: str, 
        stage: str,
        stack_name,
        **kwargs
    ) -> None:
        super().__init__(scope, stack_id, **kwargs)
            
        self.apigw_construct = ApigwConstruct(
            self,
            construct_id=f"{stack_name}_Apigw",
            stage=stage,
            stack_name=stack_name
        )
        
        self.dynamo_construct = DynamoConstruct(
            self,
            construct_id=f"{stack_name}_Dynamo",
            stage=stage,
            stack_name=stack_name
        )

        self.kms_construct = KMSConstruct(
            self,
            construct_id=f"{stack_name}_KMS",
            stage=stage,
            stack_name=stack_name,
        )
        
        self.ssm_construct = SsmConstruct(
            self,
            construct_id=f"{stack_name}Ssm",
            stage=stage,
            stack_name=stack_name,
            # atenção para esse próximo parâmetro. de preferencia deixe tudo minusculo sem _
            # isso deve corresponder ao prefixo de caminho passado no CD dos outros mss (inclusive front)
            # que acessam os parametros no ssm.
            mss_name_identification_for_path="reservationmssuser",
            api=self.apigw_construct.rest_api,
            api_gateway_resource=self.apigw_construct.api_gateway_resource
        )

        ENVIRONMENT_VARIABLES = {
            "STAGE": stage.upper(),
            "DYNAMO_TABLE_NAME": self.dynamo_construct.table.table_name,
            "DYNAMO_PARTITION_KEY": "PK",
            "DYNAMO_SORT_KEY": "SK",
            "REGION": Aws.REGION,
            "CORS_ALLOW_ORIGIN": self.apigw_construct.cors_allow_origin,
            
            # essas variáveis vêm do github actions como secrets
            
            "GRAPH_MICROSOFT_ENDPOINT": os.getenv("GRAPH_MICROSOFT_ENDPOINT"),
            "MICROSOFT_CLIENT_ID": os.getenv("MICROSOFT_CLIENT_ID"),
            "MICROSOFT_TENANT_ID": os.getenv("MICROSOFT_TENANT_ID"),
            "LOGIN_KMS_SIGN_KEY_ARN": self.kms_construct.jwt_sign_key.key_arn,
        }

        self.lambda_construct = LambdaConstruct(
            self,
            construct_id=f"{stack_name}_Lambda",
            stage=stage,
            stack_name=stack_name,
            api_gateway_resource=self.apigw_construct.api_gateway_resource,
            environment_variables=ENVIRONMENT_VARIABLES,
        )

        for function in self.lambda_construct.functions_that_need_dynamo_permissions:
            self.dynamo_construct.table.grant_read_write_data(function)

        self.kms_construct.jwt_sign_key.grant(
            self.lambda_construct.login_function,
            "kms:Sign",
            "kms:GetPublicKey",
        )

        self.kms_construct.jwt_sign_key.grant(
            self.lambda_construct.refresh_function,
            "kms:Sign",
            "kms:Verify",
            "kms:GetPublicKey",
        )

        self.kms_construct.jwt_sign_key.grant(
            self.lambda_construct.authorizer_function,
            "kms:Verify",
            "kms:GetPublicKey",
        )
