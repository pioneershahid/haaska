# Haaska for Alexa and Home Assistant

Haaska forwards Alexa Smart Home directives through AWS Lambda to Home Assistant. This project packages the adapter for Python 3.13 and provides Terraform configuration for Lambda, CloudWatch Logs, IAM, and the Alexa invoke permission. The examples use the English (UK) development skill and Login with Amazon account linking.

## Start from zero

This guide recreates the verified setup for personal use. Alexa calls a Python 3.13 Lambda function, Haaska forwards the directive to Home Assistant, and Login with Amazon (LWA) handles Alexa account linking. Use your own domain, AWS account, skill ID, Lambda ARN, and LWA credentials.

### 1. Prepare Home Assistant and the tools

- Start with a working [Home Assistant installation](https://www.home-assistant.io/installation/) and one light you can control from its dashboard. Give Home Assistant an HTTPS address that Lambda can reach over the internet, with a trusted TLS certificate.
- Add the following to `configuration.yaml`, substituting your light's entity ID. If an `alexa:` section already exists, merge the settings into it. Validate the configuration and restart Home Assistant. Add more entities after discovery works. [Home Assistant Alexa configuration](https://www.home-assistant.io/integrations/alexa.smart_home/#alexa-smart-home-integration-configuration)

  ```yaml
  alexa:
    smart_home:
      locale: en-GB
      filter:
        include_entities:
          - light.living_room
  ```

- In your Home Assistant user profile, create a **Long-lived access token** for Haaska. Save it privately for the Lambda configuration. An unauthenticated GET to `https://<your-ha-domain>/api/` should return **401**. The authenticated request should return **200** and `{"message":"API running."}`. [Home Assistant REST API](https://developers.home-assistant.io/docs/api/rest/)
- Install Python 3.13 with pip. For scripted deployment, also install Terraform, the AWS CLI, and the Alexa Skills Kit (ASK) CLI.
- Use an AWS identity with access to Lambda, IAM execution roles, and CloudWatch Logs, plus an Amazon developer account. Sign in to the Alexa app with the same Amazon account that can test the skill.

### 2. Create the development skill and Login with Amazon profile

1. In the [Alexa Developer Console](https://developer.amazon.com/alexa/console/ask), create an **English (UK)** skill using the **Smart Home** model and your own AWS endpoint. Copy the generated **Skill ID**. You'll use it to authorize Alexa to invoke Lambda. Leave the skill in the development stage. [Alexa Smart Home development guide](https://developer.amazon.com/en-US/alexa/devices/connected-devices/development-resources/smart-home-skills)
2. In Amazon Developer Console, open **Login with Amazon** and create a security profile. In **Web Settings**, get the client ID and client secret. Keep this page available so you can add the Alexa redirect URLs after configuring account linking. [Haaska setup guide](https://github.com/mike-grant/haaska/wiki/Setting-up-haaska)

### 3. Build and create the Lambda function

From the workspace root, with `python` pointing to Python 3.13:

```text
python scripts/build_lambda.py
python scripts/smoke_test.py
```

The build produces `dist/haaska.zip` with `haaska.py` and pinned dependencies at the archive root. The ZIP is built without credentials.

1. In the AWS Lambda console, select **Europe (Ireland), `eu-west-1`** for this UK/Europe example. Create a function named `haaska` using Python 3.13 and the x86_64 architecture. Create or choose a Lambda execution role with the `AWSLambdaBasicExecutionRole` policy for CloudWatch logging. [Alexa region guidance](https://developer.amazon.com/en-US/blogs/alexa/device-makers/2023/07/smart-home-discovery-alexa-july-2023) · [AWS Lambda ZIP deployment](https://docs.aws.amazon.com/lambda/latest/dg/python-package.html)
2. Upload `dist/haaska.zip` and set the handler in **Runtime settings** to `haaska.event_handler`. Start with 128 MB of memory, matching the verified deployment.
3. In **Configuration → Environment variables**, set `HA_URL` to `https://<your-ha-domain>` and `HA_TOKEN` to the Home Assistant token from step 1. **Both variables are required when using this method.** They supply the entire configuration, so the standard ZIP works without a `config.json` file. The handler uses TLS verification. Enter the token in a private administrative session, and limit access to the function's configuration.
4. In **Function overview**, add the **Alexa Smart Home** trigger. Use the exact Skill ID copied from Alexa and save. Copy the Lambda function ARN. [Alexa Lambda trigger setup](https://www.developer.amazon.com/docs/alexaplus/smarthome/implement-addon-tutorial.html)

### 4. Set the skill endpoint and finish account linking

1. In the Alexa skill's **Smart Home service endpoint** settings, select payload version **3**. Set the **Default endpoint** to the new Lambda ARN and set the **Europe** regional endpoint to the same ARN for this setup. Save the changes. [Alexa Developer Console skill configuration](https://developer.amazon.com/en-US/docs/alexa/devconsole/build-your-skill.html)
2. Open **Account Linking** in the skill, enable account linking, and enter the following settings. Use the client ID and secret from your own LWA security profile. [Amazon's LWA linking walkthrough](https://developer.amazon.com/en-US/blogs/alexa/post/Tx4WG410EHXIYQ/five-steps-before-developing-a-smart-home-skil)

   | Setting | Value |
   | --- | --- |
   | Grant type | Authorization Code Grant |
   | Authorization URI | `https://www.amazon.com/ap/oa` |
   | Access token URI | `https://api.amazon.com/auth/o2/token` |
   | Client authentication | HTTP Basic |
   | Scope | `profile:user_id` |
   | PKCE | Disabled for this LWA setup |

3. Save account linking and copy the three **Alexa Redirect URLs** shown for your skill. In your LWA security profile's **Web Settings**, add each exact URL to **Allowed Return URLs** and save. This step pairs the Alexa skill with the OAuth client. [Haaska redirect setup](https://github.com/mike-grant/haaska/wiki/Setting-up-haaska#linking-alexa-skills-kit-to-login-with-amazon)

### 5. Verify the setup end to end

1. Enable testing in the skill's **Test** tab and select **Development**. In the Alexa app, find your development skill, enable it, and complete Amazon sign-in. Verify that Alexa reports the account as linked. [Alexa Smart Home testing](https://www.developer.amazon.com/docs/alexaplus/smarthome/debug-your-smart-home-addon)
2. Run device discovery in the Alexa app. Check that the intended light appears, control it through Alexa, and verify its state in Home Assistant.
3. If linking fails, compare the Alexa redirect URLs with the LWA **Allowed Return URLs** and check that the client credentials belong to that same profile. If discovery fails after linking, check the Lambda ARN, region, trigger Skill ID, and the `/aws/lambda/haaska` CloudWatch log group. An upstream Home Assistant **401** points to the bearer token. A successful discovery with no devices points to the entity filter or entity support. A timeout calls for checking Lambda-to-Home Assistant HTTPS connectivity first. [Alexa discovery troubleshooting](https://developer.amazon.com/en-US/blogs/alexa/device-makers/2023/07/smart-home-discovery-alexa-july-2023)

## Repository layout

| Path | Purpose |
| --- | --- |
| `lambda/haaska.py` | Lambda handler adapted from Haaska |
| `lambda/requirements.txt` | Pinned runtime dependencies and wheel hashes |
| `infra/` | Terraform resources, installation settings example, and ZIP preparation |
| `scripts/` | Python build and smoke test, plus the ASK CLI wrapper |
| `skill/` | Alexa skill manifest and account-linking examples |
| `.github/workflows/` | Package checks on Python 3.11 and 3.13 |

The two files in `lambda/` are the runtime sources. The build script installs the dependencies at the root of the ZIP, adds the handler, and includes the upstream license. Upstream's Makefile provides its original ZIP build and deployment targets. Its Dockerfile provides a container with Python and the tools needed to run that build. This repository uses Python and pip for packaging and Terraform for deployment, so you can build and deploy directly from a checkout.

## Deploy Lambda with Terraform

1. Copy [`infra/installation.tfvars.example`](infra/installation.tfvars.example) to `infra/installation.auto.tfvars` and fill in your AWS account ID, region, and Alexa skill ID. For an existing installation, also set the Lambda permission statement ID to match the Alexa statement in the function's resource policy.
2. Copy [`skill/manifest.json.sample`](skill/manifest.json.sample) to `skill/manifest.json` and set both endpoint ARNs to your Lambda ARN. The snapshot helper reads its target from this file.
3. Configure the AWS CLI for your account and run `terraform -chdir=infra init`. For an existing installation, use its existing Terraform state or [import the resources](#adopt-an-existing-installation) before applying a plan.
4. Choose one configuration method. With `HA_URL` and `HA_TOKEN` configured on Lambda, use the ZIP from `python scripts/build_lambda.py` and pass `../dist/haaska.zip` as `lambda_zip`. When both variables are absent, the handler reads `config.json` from the ZIP root. [`infra/config.json.sample`](infra/config.json.sample) is only a template for that packaged-config method. To use it, copy it to an ignored path such as `infra/.local/config.json`, fill in the HTTPS URL and token, and build a private release as shown below. Setting only one variable causes the handler to fail at invocation.

```powershell
python infra/package_lambda.py build --config infra/.local/config.json --output infra/.local/haaska-release-01.zip
terraform -chdir=infra plan "-var=lambda_zip=.local/haaska-release-01.zip" "-out=.local/haaska-release-01.tfplan"
terraform -chdir=infra apply .local/haaska-release-01.tfplan
```

Keep the ZIP in place between the plan and the apply. Review the plan before applying and run Alexa discovery after the update. For a fresh Terraform-managed installation using environment variables, set `HA_URL` and `HA_TOKEN` after Terraform creates the function and before running discovery. Terraform leaves externally managed Lambda environment settings in place.

Before changing an existing function, run `python infra/package_lambda.py snapshot` to save a hash-verified copy of the active ZIP to `infra/.local/haaska-live.zip`. To roll back, plan and apply with the previous verified ZIP. Use a new filename for later snapshots and releases so the previous rollback copy stays available. [Terraform Lambda resource](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lambda_function)

### Adopt an existing installation

Terraform can create these resources with new state. For resources that already exist and are outside Terraform, first capture the deployed ZIP and use Terraform import to associate them with the addresses below. Supply `-var=lambda_zip=.local/haaska-live.zip` to each `terraform -chdir=infra import` command.

| Resource address | Import ID for this layout |
| --- | --- |
| `aws_lambda_function.haaska` | `haaska` |
| `aws_cloudwatch_log_group.haaska` | `/aws/lambda/haaska` |
| `aws_iam_role.haaska` | `lambda_basic_execution` |
| `aws_iam_role_policy_attachment.haaska_basic_execution` | `lambda_basic_execution/arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole` |
| `aws_lambda_permission.alexa` | `haaska/<existing-statement-id>` |

Review the adoption plan against the snapshot before making changes. Retain the state privately and use it for subsequent deployments.

## Update Alexa configuration with ASK CLI

With an authenticated ASK CLI profile, the skill manifest and Login with Amazon account-linking settings can be updated independently. Set the real client ID and secret in `skill/account-linking.json`, copied from [the example](skill/account-linking.json.sample).

```bash
bash scripts/deploy-skill.sh YOUR_SKILL_ID
bash scripts/deploy-skill.sh YOUR_SKILL_ID --account-linking
```

The commands target the development stage. Register Alexa's return URLs in the Login with Amazon security profile, and complete consent in the Alexa app. For a Lambda ZIP update that keeps the same ARN and OAuth settings, the existing link can stay in place. [Amazon account-linking API](https://developer.amazon.com/en-US/docs/alexa/smapi/account-linking-operations.html)

## Publishing this repository

Commit source, scripts, Terraform configuration, examples, the Terraform provider lock file, and the license. Review `git status --short` before committing. Keep installed manifests, account-linking credentials, private config, Terraform state and variable files, ZIPs, plans, build caches, and the local snapshot directories off GitHub. The [ignore rules](.gitignore) cover these paths when using Git. If uploading through the browser, select the source files explicitly. Keep a private copy of the live ZIP and Terraform state for recovery.

## Credits and license

[`lambda/haaska.py`](lambda/haaska.py) is adapted from [Mike Grant's Haaska repository](https://github.com/mike-grant/haaska). Thanks to Mike Grant and contributors for maintaining the fork, Michael Auchter for creating the original Haaska, Phil Frost for the Home Assistant Smart Home API work, and Anthony Lavado for documentation and maintenance. The upstream copyright notices and [MIT license](LICENSE) are included.
